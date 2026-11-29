import { expect, test } from '@playwright/test'

test('app loads and the tabs switch pages', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'BillBridge' })).toBeVisible()

  await page.getByRole('tab', { name: 'Evaluation' }).click()
  await expect(page).toHaveURL(/\/evaluation$/)
  await expect(page.getByRole('heading', { name: 'Evaluation' })).toBeVisible()
})
