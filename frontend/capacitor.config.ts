import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId: 'in.ac.niser.sdg.app',
  appName: 'NISER App',
  webDir: 'dist',
  server: {
    // The server has no HTTPS, and Android won't let an https:// page call it.
    androidScheme: 'http',
    cleartext: true,
  },
};

export default config;
