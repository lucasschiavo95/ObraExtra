import os
from pathlib import Path


def launch(playwright):
    if os.getenv("LAYOUT_BROWSER") == "webkit":
        return playwright.webkit.launch()
    return playwright.chromium.launch(executable_path=os.getenv("CHROMIUM"))


def snapshot(page, name, *, folder=""):
    if root := os.getenv("SCREENSHOTS"):
        target = Path(root) / folder
        target.mkdir(parents=True, exist_ok=True)
        page.screenshot(
            path=target / (name + ".png"),
            full_page=True,
            caret="hide",
            mask=[page.locator("#url")],
            mask_color="#dce9de",
        )
