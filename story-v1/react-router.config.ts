import type { Config } from '@react-router/dev/config';

export default {
  appDirectory: 'src',
  buildDirectory: 'dist', // the site itself is dist/client
  ssr: false,
} satisfies Config;
