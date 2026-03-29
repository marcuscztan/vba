"""
Microsoft Forms auto-submitter
Fills each multiple-choice question with the first available option and submits.
Repeats `NUM_SUBMISSIONS` times.
"""

import asyncio
import sys
from playwright.async_api import async_playwright

FORM_URL = "https://forms.office.com/r/RRqQV9BqAR"
NUM_SUBMISSIONS = 10  # change as needed


async def submit_once(page, submission_number: int) -> bool:
    await page.goto(FORM_URL, wait_until="networkidle")
    await page.wait_for_selector("div[class*='question']", timeout=15000)

    radio_groups = await page.evaluate("""
        () => {
            const groups = document.querySelectorAll('[role="radiogroup"]');
            return Array.from(groups).map((g, i) => {
                const firstChoice = g.querySelector('[role="radio"]');
                return { groupIndex: i, hasChoice: !!firstChoice };
            });
        }
    """)

    print(f"  Submission {submission_number}: found {len(radio_groups)} radio group(s)")

    radio_groups_els = await page.query_selector_all('[role="radiogroup"]')
    for i, group in enumerate(radio_groups_els):
        first_radio = await group.query_selector('[role="radio"]')
        if first_radio:
            await first_radio.click()
            await page.wait_for_timeout(200)
        else:
            print(f"  Warning: no radio option found in group {i}")

    checkbox_groups = await page.query_selector_all('[role="group"]')
    for group in checkbox_groups:
        first_cb = await group.query_selector('[role="checkbox"]')
        if first_cb:
            is_checked = await first_cb.get_attribute("aria-checked")
            if is_checked != "true":
                await first_cb.click()
                await page.wait_for_timeout(200)

    submit_btn = await page.query_selector(
        'button[data-automation-id="submitButton"], '
        'button.__submit-button__, '
        'button:has-text("Submit")'
    )
    if not submit_btn:
        print(f"  Submission {submission_number}: Submit button not found!")
        return False

    await submit_btn.click()

    try:
        await page.wait_for_selector(
            "div[data-automation-id='successPage'], "
            "div[class*='thank-you'], "
            "div:has-text('Your response was submitted')",
            timeout=10000
        )
        print(f"  Submission {submission_number}: SUCCESS")
        return True
    except Exception:
        if "thankyou" in page.url.lower() or "submitted" in page.url.lower():
            print(f"  Submission {submission_number}: SUCCESS (redirect)")
            return True
        print(f"  Submission {submission_number}: Could not confirm submission (check manually)")
        return False


async def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else NUM_SUBMISSIONS
    print(f"Starting {n} form submission(s) to {FORM_URL}\n")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()

        successes = 0
        for i in range(1, n + 1):
            try:
                ok = await submit_once(page, i)
                if ok:
                    successes += 1
            except Exception as e:
                print(f"  Submission {i}: ERROR - {e}")

            if i < n:
                await asyncio.sleep(1)

        await browser.close()

    print(f"\nDone: {successes}/{n} submissions successful.")


if __name__ == "__main__":
    asyncio.run(main())
