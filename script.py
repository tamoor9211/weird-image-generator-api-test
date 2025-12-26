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
            # Try various selectors for the select model dropdown
            model_selectors = [
                'button:has-text("Select model")',
                'button:has-text("Select model...")',
                # When a model is already selected, it shows the model name
                'button[class*="model"]:has-text("gemini")',
                'button[class*="model"]:has-text("claude")',
                'button[class*="model"]:has-text("gpt")',
                'button[class*="model"]:has-text("llama")',
                'button[class*="model"]:has-text("mistral")',
                'button[class*="model"]:has-text("dalle")',
                'button[class*="model"]:has-text("midjourney")',
                'button[class*="model"]:has-text("stable")',
                'button[class*="model"]:has-text("flux")',
                # Generic model selectors
                '[data-testid="model-selector"]',
                '.model-selector',
                'div[role="button"]:has-text("model")',
                'button[class*="model"]',
                # Fallback: look for any button that might be the model selector
                'button[class*="select"]',
                'div[class*="select"]:has-text("model")',
            ]

            for selector in model_selectors:
                try:
                    element = await self.page.wait_for_selector(selector, timeout=2000)
                    if element:
                        # Check if this element is visible and clickable
                        is_visible = await element.is_visible()
                        if is_visible:
                            await element.click()
                            print("✓ Clicked select model dropdown")
                            return True
                except:
                    continue

            print("✗ Could not find select model dropdown")
            return False
        except Exception as e:
            print(f"✗ Error clicking select model: {e}")
            return False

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

        # Click select model dropdown first
        if not await self.click_select_model():
            return False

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