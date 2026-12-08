/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Where the server is, e.g. http://10.0.0.5:8080. Only the Android build sets it. */
  readonly VITE_SERVER_URL?: string;
}
