import { useEffect, useState } from "react";
import { apiRequest } from "@/lib/queryClient";
import { Loader2 } from "lucide-react";

export default function CareSetPage() {
  const [token, setToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchToken() {
      try {
        // If we already have a token in session storage, use it first to speed up loading
        const cachedToken = sessionStorage.getItem("careset_sso_token");
        if (cachedToken) {
          setToken(cachedToken);
          setLoading(false);
        }

        // Always fetch a fresh token from the backend to ensure it's not expired
        const response = await apiRequest("GET", "/api/auth/sso-token");
        const data = await response.json();
        
        setToken(data.token);
        sessionStorage.setItem("careset_sso_token", data.token);
        // Set a cookie so the Streamlit iframe can read it even on refresh
        document.cookie = `careset_sso_token=${data.token}; path=/; max-age=86400; SameSite=Lax`;
      } catch (err) {
        console.error("Failed to fetch SSO token:", err);
        // Only show error if we don't even have a cached token
        if (!sessionStorage.getItem("careset_sso_token")) {
          setError("Failed to authenticate with CareSet. Please try logging in again.");
        }
      } finally {
        setLoading(false);
      }
    }
    fetchToken();
  }, []);

  if (loading) {
    return (
      <div className="flex h-screen w-full items-center justify-center bg-background">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
        <span className="ml-2 text-lg">Initializing CareSet...</span>
      </div>
    );
  }

  if (error || !token) {
    return (
      <div className="flex h-screen w-full flex-col items-center justify-center bg-background p-4">
        <h1 className="text-2xl font-bold text-destructive mb-2">Authentication Error</h1>
        <p className="text-muted-foreground">{error || "Unable to retrieve access token."}</p>
        <button 
          onClick={() => window.location.href = "/"}
          className="mt-4 px-4 py-2 bg-primary text-primary-foreground rounded-md"
        >
          Return to Dashboard
        </button>
      </div>
    );
  }

  // The URL for the iframe, including the SSO token
  const iframeUrl = `/careset?sso_token=${token}`;

  return (
    <div className="flex h-screen w-full overflow-hidden">
      <iframe
        src={iframeUrl}
        className="h-full w-full border-none"
        title="CareSet Infrastructure Management"
        allow="clipboard-read; clipboard-write; geolocation"
      />
    </div>
  );
}
