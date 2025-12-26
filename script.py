import asyncio
import os
from datetime import datetime
from playwright.async_api import async_playwright, Page
import base64

class LMArenaImageScraper:
    def __init__(self, output_dir="scraped_images", user_data_dir=None, browser_type="chromium"):
        self.url = "https://lmarena.ai/?mode=direct"
        self.output_dir = output_dir
        self.user_data_dir = user_data_dir
        self.browser_type = browser_type  # "chromium" or "firefox"
        self.page = None
        self.browser = None
        
        # Create output directory if it doesn't exist
        os.makedirs(output_dir, exist_ok=True)
    
    async def initialize(self):
        """Initialize the browser and page"""
        playwright = await async_playwright().start()
        
        # Get system browser path from environment
        chromium_path = os.environ.get('PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH')
        firefox_path = os.environ.get('PLAYWRIGHT_FIREFOX_EXECUTABLE_PATH')
        
        launch_args = [
            '--no-sandbox',
            '--disable-setuid-sandbox',
            '--disable-dev-shm-usage',
            '--disable-blink-features=AutomationControlled'
        ]
        
        # Select browser type
        if self.browser_type == "firefox":
            browser_launcher = playwright.firefox
            executable_path = firefox_path if firefox_path and os.path.exists(firefox_path) else None
            # Firefox doesn't need chromium-specific args
            launch_args = []
        else:
            browser_launcher = playwright.chromium
            executable_path = chromium_path if chromium_path and os.path.exists(chromium_path) else None
        
        # If user data directory is provided, use persistent context
        if self.user_data_dir:
            print(f"✓ Using browser profile: {self.user_data_dir}")
            
            if self.browser_type == "firefox":
                # Firefox uses launch_persistent_context differently
                context = await browser_launcher.launch_persistent_context(
                    self.user_data_dir,
                    headless=False,
                    executable_path=executable_path,
                    firefox_user_prefs={
                        "media.navigator.permission.disabled": True,
                        "permissions.default.microphone": 1,
                        "permissions.default.camera": 1,
                    }
                )
            else:
                context = await browser_launcher.launch_persistent_context(
                    self.user_data_dir,
                    headless=False,
                    executable_path=executable_path,
                    args=launch_args,
                    channel=None
                )
            
            self.page = context.pages[0] if context.pages else await context.new_page()
            self.browser = context
        else:
            # Use temporary browser without saved data
            if executable_path:
                self.browser = await browser_launcher.launch(
                    headless=False,
                    executable_path=executable_path,
                    args=launch_args if self.browser_type != "firefox" else []
                )
                print(f"✓ Using system {self.browser_type}: {executable_path}")
            else:
                self.browser = await browser_launcher.launch(headless=False)
                print(f"✓ Using Playwright's bundled {self.browser_type}")
            
            self.page = await self.browser.new_page()
        
        await self.page.goto(self.url, wait_until="networkidle")
        print(f"✓ Loaded {self.url}")
        
        # Wait for page to be fully interactive
        await asyncio.sleep(3)
    
    async def enter_prompt(self, prompt: str):
        """Enter a prompt into the text input field"""
        try:
            # Look for textarea or input field
            textarea = await self.page.wait_for_selector('textarea, input[type="text"]', timeout=10000)
            await textarea.fill(prompt)
            print(f"✓ Entered prompt: {prompt}")
            return True
        except Exception as e:
            print(f"✗ Error entering prompt: {e}")
            return False
    
    async def get_current_model(self):
        """Get the currently selected model name"""
        try:
            model_selectors = [
                'button:has-text("gemini")',
                'button:has-text("claude")',
                'button:has-text("gpt")',
                'button:has-text("llama")',
                'button:has-text("mistral")',
                'button:has-text("dalle")',
                'button:has-text("midjourney")',
                'button:has-text("stable")',
                'button:has-text("flux")',
            ]

            for selector in model_selectors:
                try:
                    element = await self.page.wait_for_selector(selector, timeout=1000)
                    if element:
                        model_text = await element.inner_text()
                        return model_text.strip()
                except:
                    continue

            return None
        except Exception as e:
            print(f"✗ Error getting current model: {e}")
            return None

    async def click_select_model(self):
        """Click the select model dropdown"""
        try:
            print("🎯 Attempting to find model selector...")

            # First, let's try to find any button that might be clickable and contains model-related text
            all_buttons = await self.page.query_selector_all('button')
            model_candidates = []

            for i, button in enumerate(all_buttons):
                try:
                    text = await button.inner_text()
                    class_attr = await button.get_attribute('class') or ''
                    is_visible = await button.is_visible()

                    # Look for buttons that might be model selectors
                    if (is_visible and
                        ('model' in text.lower() or
                         'select' in class_attr.lower() or
                         'model' in class_attr.lower() or
                         text.strip() == '')):  # Empty text buttons are often dropdowns

                        model_candidates.append((i, button, text, class_attr))
                        print(f"  🎯 Candidate {i}: '{text}' | class: '{class_attr}'")

                except:
                    continue

            # Try clicking on the best candidates
            for i, (index, button, text, class_attr) in enumerate(model_candidates):
                try:
                    print(f"🔘 Attempting to click candidate {index}: '{text}'")

                    # Scroll element into view first
                    await button.scroll_into_view_if_needed()

                    # Try clicking
                    await button.click()
                    print("✓ Clicked select model dropdown")

                    # Wait for dropdown to potentially open
                    await asyncio.sleep(2)

                    # Check if dropdown options appeared
                    dropdown_visible = await self.check_dropdown_options()
                    if dropdown_visible:
                        print("✓ Dropdown options are now visible")
                        return True
                    else:
                        print("✗ Dropdown options did not appear, trying next candidate...")

                except Exception as e:
                    print(f"✗ Error clicking candidate {index}: {e}")
                    continue

            print("✗ Could not find a working select model dropdown")
            return False
        except Exception as e:
            print(f"✗ Error clicking select model: {e}")
            return False

    async def check_dropdown_options(self):
        """Check if dropdown options are visible"""
        try:
            print("🔍 Checking for dropdown options...")

            # Look for common dropdown option selectors
            option_selectors = [
                'div[class*="option"]',
                'div[class*="menu"]',
                'div[role="option"]',
                'li[class*="option"]',
                '.dropdown-menu',
                '.select-options',
                '[class*="model"]:has-text("gemini")',
                '[class*="model"]:has-text("claude")',
                # More generic selectors for any dropdown
                'div[class*="dropdown"]',
                'div[class*="popup"]',
                'div[class*="modal"]',
                'ul[class*="list"]',
                'div[style*="position: absolute"]',
                'div[style*="z-index"]',
            ]

            for selector in option_selectors:
                try:
                    elements = await self.page.query_selector_all(selector)
                    if elements and len(elements) > 0:
                        # Check if any are visible
                        visible_count = 0
                        for elem in elements[:5]:  # Check first 5 elements
                            if await elem.is_visible():
                                visible_count += 1
                                if visible_count >= 1:  # If we find at least one visible element
                                    print(f"  ✓ Found visible dropdown option with selector: {selector}")
                                    return True
                except:
                    continue

            # Also check for any new elements that appeared (indicating a dropdown opened)
            print("  📊 Checking for newly appeared elements...")
            all_divs = await self.page.query_selector_all('div')
            visible_divs = [div for div in all_divs if await div.is_visible()]

            # If we have many visible divs, a dropdown might have opened
            if len(visible_divs) > 20:  # Arbitrary threshold
                print(f"  ✓ Many visible divs detected ({len(visible_divs)}), dropdown likely opened")
                return True

            return False
        except Exception as e:
            print(f"✗ Error checking dropdown options: {e}")
            return False

    async def inspect_model_selector_area(self):
        """Inspect the page structure around model selection"""
        try:
            print("🔍 Looking for model selector elements...")

            # Look for buttons that might be model selectors
            buttons = await self.page.query_selector_all('button')
            print(f"📊 Found {len(buttons)} buttons on page")

            for i, button in enumerate(buttons[:10]):  # Check first 10 buttons
                try:
                    text = await button.inner_text()
                    class_attr = await button.get_attribute('class') or ''
                    role = await button.get_attribute('role') or ''
                    is_visible = await button.is_visible()

                    if is_visible and ('model' in text.lower() or 'select' in class_attr.lower() or 'model' in class_attr.lower()):
                        print(f"  🔘 Button {i}: '{text}' | class: '{class_attr}' | role: '{role}'")

                    # If it has "select" in class, it's likely our target
                    if 'select' in class_attr.lower() and is_visible:
                        print(f"    🎯 SELECT CANDIDATE: Button {i}: '{text}' | class: '{class_attr}'")

                except Exception as e:
                    print(f"    Error inspecting button {i}: {e}")

            # Look for divs with role button that might be model selectors
            divs = await self.page.query_selector_all('div[role="button"]')
            print(f"📊 Found {len(divs)} divs with role='button'")

            for i, div in enumerate(divs[:10]):  # Check first 10 divs
                try:
                    text = await div.inner_text()
                    class_attr = await div.get_attribute('class') or ''
                    is_visible = await div.is_visible()

                    if is_visible and ('model' in text.lower() or 'select' in class_attr.lower() or 'model' in class_attr.lower()):
                        print(f"  📦 Div {i}: '{text}' | class: '{class_attr}'")

                except Exception as e:
                    print(f"    Error inspecting div {i}: {e}")

        except Exception as e:
            print(f"✗ Error inspecting page: {e}")

    async def list_available_models(self):
        """List all available models in the dropdown"""
        try:
            print("🔍 Looking for available models in dropdown...")

            # Look for model options in the dropdown
            model_options = [
                'div[class*="option"]:has-text("gemini")',
                'div[class*="option"]:has-text("claude")',
                'div[class*="option"]:has-text("gpt")',
                'div[class*="option"]:has-text("llama")',
                'div[class*="option"]:has-text("mistral")',
                'div[class*="option"]:has-text("dalle")',
                'div[class*="option"]:has-text("midjourney")',
                'div[class*="option"]:has-text("stable")',
                'div[class*="option"]:has-text("flux")',
                'div[role="option"]:has-text("gemini")',
                'div[role="option"]:has-text("claude")',
                'div[role="option"]:has-text("gpt")',
                'div[role="option"]:has-text("llama")',
                'div[role="option"]:has-text("mistral")',
                'div[role="option"]:has-text("dalle")',
                'div[role="option"]:has-text("midjourney")',
                'div[role="option"]:has-text("stable")',
                'div[role="option"]:has-text("flux")',
            ]

            found_models = []

            for selector in model_options:
                try:
                    elements = await self.page.query_selector_all(selector)
                    for elem in elements:
                        if await elem.is_visible():
                            text = await elem.inner_text()
                            if text.strip() and text.strip() not in found_models:
                                found_models.append(text.strip())
                                print(f"  📋 Found model: {text.strip()}")
                except:
                    continue

            if found_models:
                print(f"✓ Total models found: {len(found_models)}")
                return found_models
            else:
                print("✗ No models found in dropdown")
                return []

        except Exception as e:
            print(f"✗ Error listing models: {e}")
            return []

    async def click_generate_button(self):
        """Click the generate/submit button"""
        try:
            # Try various common button selectors
            button_selectors = [
                'button:has-text("Generate")',
                'button:has-text("Submit")',
                'button[type="submit"]',
                'button:has-text("Send")',
                'button:has-text("Create")',
            ]

            for selector in button_selectors:
                try:
                    button = await self.page.wait_for_selector(selector, timeout=2000)
                    if button:
                        await button.click()
                        print("✓ Clicked generate button")
                        return True
                except:
                    continue

            print("✗ Could not find generate button")
            return False
        except Exception as e:
            print(f"✗ Error clicking button: {e}")
            return False
    
    async def wait_for_images(self, timeout=60000):
        """Wait for images to be generated"""
        try:
            # Wait for img tags to appear
            await self.page.wait_for_selector('img[src^="http"], img[src^="data:image"]', timeout=timeout)
            print("✓ Images detected")
            await asyncio.sleep(2)  # Extra wait for images to fully load
            return True
        except Exception as e:
            print(f"✗ Timeout waiting for images: {e}")
            return False
    
    async def scrape_images(self, prompt_name="image"):
        """Scrape all generated images from the page"""
        try:
            # Get all image elements
            images = await self.page.query_selector_all('img')
            saved_count = 0
            
            for idx, img in enumerate(images):
                try:
                    src = await img.get_attribute('src')
                    
                    # Skip if no src or if it's an icon/logo
                    if not src or 'icon' in src.lower() or 'logo' in src.lower():
                        continue
                    
                    # Get image dimensions to filter out small images
                    width = await img.evaluate('el => el.naturalWidth')
                    height = await img.evaluate('el => el.naturalHeight')
                    
                    # Skip small images (likely UI elements)
                    if width < 100 or height < 100:
                        continue
                    
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"{prompt_name}_{timestamp}_{idx}.png"
                    filepath = os.path.join(self.output_dir, filename)
                    
                    # Handle data URLs (base64 encoded images)
                    if src.startswith('data:image'):
                        # Extract base64 data
                        base64_data = src.split(',')[1]
                        img_data = base64.b64decode(base64_data)
                        with open(filepath, 'wb') as f:
                            f.write(img_data)
                        saved_count += 1
                        print(f"✓ Saved {filename} ({width}x{height})")
                    
                    # Handle regular URLs
                    elif src.startswith('http'):
                        # Download the image
                        response = await self.page.request.get(src)
                        with open(filepath, 'wb') as f:
                            f.write(await response.body())
                        saved_count += 1
                        print(f"✓ Saved {filename} ({width}x{height})")
                
                except Exception as e:
                    print(f"✗ Error saving image {idx}: {e}")
                    continue
            
            print(f"\n✓ Total images saved: {saved_count}")
            return saved_count
        
        except Exception as e:
            print(f"✗ Error scraping images: {e}")
            return 0
    
    async def generate_and_scrape(self, prompt: str, prompt_name=None):
        """Complete workflow: enter prompt, generate, and scrape images"""
        if not prompt_name:
            prompt_name = prompt[:30].replace(" ", "_")

        print(f"\n{'='*60}")
        print(f"Generating images for: {prompt}")
        print(f"{'='*60}\n")

        # Check current model before clicking
        current_model = await self.get_current_model()
        if current_model:
            print(f"✓ Current model: {current_model}")

        # Debug: Let's inspect the page structure around model selection
        print("🔍 Inspecting page structure for model selector...")
        await self.inspect_model_selector_area()

        # Click select model dropdown first
        if not await self.click_select_model():
            return False

        # List available models in the dropdown
        available_models = await self.list_available_models()
        if available_models:
            print(f"📝 Available models: {', '.join(available_models)}")
        else:
            print("⚠️ No models found in dropdown, continuing anyway...")

        # Enter prompt
        if not await self.enter_prompt(prompt):
            return False

        # Click generate
        if not await self.click_generate_button():
            return False

        # Wait for images
        if not await self.wait_for_images():
            return False

        # Scrape images
        count = await self.scrape_images(prompt_name)
        return count > 0
    
    async def close(self):
        """Close the browser"""
        if self.browser:
            await self.browser.close()
            print("\n✓ Browser closed")


async def main():
    """Main execution function"""
    
    # ============================================================
    # BROWSER CONFIGURATION
    # ============================================================
    
    # OPTION 1: Use Chromium with persistent profile (RECOMMENDED)
    # This will SAVE your login and keep you logged in next time!
    browser_type = "chromium"
    user_data_dir = os.path.expanduser("~/.config/playwright-chromium-profile")
    
    # OPTION 2: Use clean browser (starts fresh every time, no saved logins)
    # browser_type = "chromium"
    # user_data_dir = None
    
    # OPTION 3: For Zen Browser (if zen-browser executable is found)
    # browser_type = "firefox"
    # user_data_dir = os.path.expanduser("~/.zen/y5dkgc3q.Default Profile")
    
    # OPTION 4: Use your actual Chromium browser profile
    # browser_type = "chromium"
    # user_data_dir = os.path.expanduser("~/.config/chromium/Default")
    
    # For Chromium-based browsers - COMMENT OUT IF USING ZEN:
    # browser_type = "chromium"
    # user_data_dir = os.path.expanduser("~/.config/chromium")
    # user_data_dir = os.path.expanduser("~/.config/google-chrome")
    # user_data_dir = os.path.expanduser("~/.config/BraveSoftware/Brave-Browser")
    
    # Use clean browser without any profiles:
    # user_data_dir = None
    
    # ============================================================
    
    scraper = LMArenaImageScraper(
        output_dir="lmarena_images",
        user_data_dir=user_data_dir,
        browser_type=browser_type
    )
    
    try:
        # Initialize browser
        await scraper.initialize()
        
        # Example: Generate images with different prompts
        prompts = [
            "A serene mountain landscape at sunset",
            "A futuristic city with flying cars",
            "A cute robot playing with a cat"
        ]
        
        for prompt in prompts:
            await scraper.generate_and_scrape(prompt)
            await asyncio.sleep(3)  # Wait between requests
        
        # Keep browser open for inspection (optional)
        print("\nPress Enter to close the browser...")
        input()
        
    except Exception as e:
        print(f"✗ Error in main execution: {e}")
    
    finally:
        await scraper.close()


if __name__ == "__main__":
    # Run the scraper
    asyncio.run(main())