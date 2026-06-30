// @ts-check
const { test, expect } = require('@playwright/test');

test('has title', async ({ page }) => {
  await page.goto('http://localhost:8080/');
  await expect(page).toHaveTitle(/AeroStrike/);
});

test('stage selection works', async ({ page }) => {
  await page.goto('http://localhost:8080/');
  
  // Click on first stage card
  await page.locator('#stage-grid > div').first().click();
  
  // Check that some visual feedback for selection happens (e.g. active class or text)
  await expect(page.locator('#stage-grid > div').first()).toHaveClass(/active|border/);
});

test('launch button exists and is clickable', async ({ page }) => {
  await page.goto('http://localhost:8080/');
  
  const launchButton = page.getByRole('button', { name: /LAUNCH MISSION/i });
  await expect(launchButton).toBeVisible();
  
  // We don't actually click it in test as it would try to launch the Python game
  // Just verify it exists and has correct text
  await expect(launchButton).toContainText(/LAUNCH/i);
});

test('difficulty selection changes', async ({ page }) => {
  await page.goto('http://localhost:8080/');
  
  const hardButton = page.locator('[data-diff="hard"]');
  await hardButton.click();
  
  await expect(hardButton).toHaveClass(/active|border/);
});

test('save to file checkbox is present', async ({ page }) => {
  await page.goto('http://localhost:8080/');
  
  const checkbox = page.locator('#save-to-file');
  await expect(checkbox).toBeVisible();
  await expect(checkbox).toBeChecked(); // default
});
