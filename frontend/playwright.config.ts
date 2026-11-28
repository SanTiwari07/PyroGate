import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  use: { ...devices['Desktop Edge'], baseURL: 'http://127.0.0.1:5173', screenshot: 'only-on-failure' },
  testDir: './tests',
})
