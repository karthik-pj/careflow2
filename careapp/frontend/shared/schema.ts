export interface AppConfig {
  appId: string;
  name: string;
  subtitle: string;
  description: string;
  useCases: string;
  pageUrl: string | null;
  datasheetUrl: string | null;
  color: string;
  updatedAt?: string;
}

