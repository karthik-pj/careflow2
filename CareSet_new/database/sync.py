import os
import logging
from sqlalchemy import create_engine, text, MetaData, Table
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("DataSync")

def sync_from_replit():
    remote_url = os.getenv("REPLIT_DATABASE_URL")
    local_url = os.getenv("DATABASE_URL")
    
    if not remote_url:
        logger.error("No REPLIT_DATABASE_URL found in environment. Skipping sync.")
        return

    try:
        # Create engines
        # Replace postgresql:// with postgresql+psycopg:// for compatibility if needed
        remote_engine = create_engine(remote_url.replace("postgresql://", "postgresql+psycopg://"))
        local_engine = create_engine(local_url.replace("postgresql://", "postgresql+psycopg://"))
        
        # Tables to sync in order of dependency
        tables_to_sync = [
            "buildings",
            "floors",
            "gateways",
            "beacons",
            "alert_zones",
            "gateway_plans",
            "planned_gateways",
            "mqtt_config"
        ]
        
        with remote_engine.connect() as remote_conn:
            with local_engine.connect() as local_conn:
                for table_name in tables_to_sync:
                    logger.info(f"Syncing table: {table_name}...")
                    
                    # 1. Fetch data from remote
                    try:
                        # Assuming remote uses public schema or we need to detect
                        result = remote_conn.execute(text(f"SELECT * FROM {table_name}"))
                        rows = [dict(row._mapping) for row in result]
                        
                        if not rows:
                            logger.info(f"No data found in remote table {table_name}.")
                            continue

                        # Get local column names
                        local_cols_query = text(f"""
                            SELECT column_name FROM information_schema.columns 
                            WHERE table_schema = 'careset1' AND table_name = :table
                        """)
                        local_cols = [r[0] for r in local_conn.execute(local_cols_query, {"table": table_name})]

                        # 2. Insert into local careset1 schema
                        for row in rows:
                            # Filter row to only include columns that exist locally
                            filtered_row = {k: v for k, v in row.items() if k in local_cols}
                            
                            columns = ", ".join(filtered_row.keys())
                            placeholders = ", ".join([f":{k}" for k in filtered_row.keys()])
                            
                            # Use ON CONFLICT to update if ID exists
                            upsert_stmt = text(f"""
                                INSERT INTO careset1.{table_name} ({columns})
                                VALUES ({placeholders})
                                ON CONFLICT (id) DO UPDATE SET
                                {", ".join([f"{k} = EXCLUDED.{k}" for k in filtered_row.keys() if k != 'id'])}
                            """)
                            
                            local_conn.execute(upsert_stmt, filtered_row)
                        
                        local_conn.commit()
                        logger.info(f"Successfully synced {len(rows)} rows for {table_name}.")
                        
                    except Exception as e:
                        logger.error(f"Failed to sync table {table_name}: {e}")
                        continue
                        
        logger.info("Database synchronization complete.")
        
    except Exception as e:
        logger.error(f"Synchronization failed: {e}")

if __name__ == "__main__":
    sync_from_replit()
