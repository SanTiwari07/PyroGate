import { expect, type Page } from '@playwright/test'

export async function start(page: Page, mode: 'scenario' | 'image') {
  await page.goto('/')
  await page.getByRole('link', { name: 'Get Started' }).first().click()
  await page.getByRole('link', { name: mode === 'image' ? /^Upload an image/ : /^Run a test scenario/ }).click()
}

export async function scenario(page: Page, name: RegExp) {
  await start(page, 'scenario')
  await page.getByRole('radio', { name }).check()
  await page.getByRole('button', { name: 'Run test scenario' }).click()
  await expect(page.getByRole('heading', { name: 'Inspection analysis' })).toBeVisible()
}

export async function toSorting(page: Page) {
  await page.getByRole('link', { name: 'See safety decision' }).click()
  await page.getByRole('link', { name: 'View sorting process' }).click()
  await expect(page.getByRole('heading', { name: 'Sorting process' })).toBeVisible()
}

export async function closeLab(page: Page) {
  await page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link', { name: 'Technology' }).click()
  await page.getByRole('link', { name: /Hardware lab Explore/ }).click()
  const lab = page.getByRole('region', { name: 'Virtual Hardware Lab' })
  await lab.getByRole('button', { name: 'End lab session' }).click()
  await expect(lab.getByText('Lab stopped')).toBeVisible()
}
