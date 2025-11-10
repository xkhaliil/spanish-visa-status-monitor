from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import Select
import time
import pytesseract
from PIL import Image
import io
import base64
import re
import os
import sys
import traceback

# Set the path to Tesseract executable
# On GitHub Actions (Linux), tesseract is already in PATH
# On Windows, we need to specify the full path
if os.name == 'nt':  # Windows
    pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
else:  # Linux/Mac - tesseract should be in PATH
    pytesseract.pytesseract.tesseract_cmd = 'tesseract'

def get_captcha_text(driver):
    try:
        # Clean up captcha directory if it exists
        captcha_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'captcha_images')
        if os.path.exists(captcha_dir):
            import shutil
            shutil.rmtree(captcha_dir)
    except:
        pass
        
    try:
        # Find the captcha image and get its src attribute
        captcha_img = driver.find_element(By.ID, "imagenCaptcha")
        img_url = captcha_img.get_attribute('src')
        
        # Open new window for captcha
        original_window = driver.current_window_handle
        driver.execute_script("window.open('');")
        driver.switch_to.window(driver.window_handles[-1])
        
        try:
            # Load captcha in new window
            driver.get(img_url)
            
            # Take screenshot of the entire page (which will be just the captcha image)
            img_data = driver.get_screenshot_as_png()
            
        finally:
            # Close captcha window and switch back to main window
            driver.close()
            driver.switch_to.window(original_window)
        
        # Convert to PIL Image
        img = Image.open(io.BytesIO(img_data))
        
        # Resize image to make it larger (can help with OCR)
        width, height = img.size
        img = img.resize((width * 2, height * 2), Image.Resampling.LANCZOS)
        
        # Convert to grayscale
        img = img.convert('L')
        
        # Increase contrast
        processed_img = img.point(lambda x: 0 if x < 140 else 255)
        
        # Try different OCR configurations optimized for 6-digit numbers
        configs = [
            '--psm 13 --oem 3 -c tessedit_char_whitelist=0123456789 -c tessedit_char_length_max=6',
            '--psm 7 --oem 3 -c tessedit_char_whitelist=0123456789 -c tessedit_char_length_max=6',
            '--psm 6 --oem 3 -c tessedit_char_whitelist=0123456789 -c tessedit_char_length_max=6',
            '--psm 8 --oem 3 -c tessedit_char_whitelist=0123456789 -c tessedit_char_length_max=6'
        ]
        
        best_text = None
        best_config = None
        for i, config in enumerate(configs):
            # Use pytesseract to extract text
            captcha_text = pytesseract.image_to_string(processed_img, config=config)
            # Clean the text - keep only numbers
            captcha_text = ''.join(re.findall(r'\d', captcha_text))
            # Only accept exactly 6 digits
            if len(captcha_text) == 6:
                best_text = captcha_text
                best_config = config
                print(f"Successfully processed captcha with config: {config}")
                break
                
        if best_text:
            print(f"Successfully read captcha: {best_text}")
            return best_text
        else:
            print("Could not read captcha clearly")
            return None
            
    except Exception as e:
        print(f"Error reading captcha: {str(e)}")
        return None

def check_captcha_error(driver):
    try:
        # Check for error message
        error_element = driver.find_element(By.ID, "CompararCaptcha")
        if error_element.is_displayed():
            error_text = error_element.text
            if "Los números escritos no concuerdan con la imagen" in error_text:
                return True
        return False
    except:
        return False

def check_success(driver):
    try:
        # Wait explicitly for the redirect URL
        wait = WebDriverWait(driver, 10)
        wait.until(lambda driver: "ConsultarTramite/DatosConsulta.aspx" in driver.current_url)
        
        # Double check we're at the right URL
        current_url = driver.current_url
        if "ConsultarTramite/DatosConsulta.aspx" in current_url:
            print(f"Successfully redirected to: {current_url}")
            
            # Wait for status elements to be present
            wait.until(EC.presence_of_element_located((By.ID, "ContentPlaceHolderConsulta_TituloEstado")))
            wait.until(EC.presence_of_element_located((By.ID, "ContentPlaceHolderConsulta_DescEstado")))
            
            # Get status information
            status_title = driver.find_element(By.ID, "ContentPlaceHolderConsulta_TituloEstado").text
            status_desc = driver.find_element(By.ID, "ContentPlaceHolderConsulta_DescEstado").text
            
            # Get current date and time
            current_datetime = time.strftime("%d-%m-%Y %H:%M:%S")
            
            # Check if status has changed from default
            is_status_changed = (status_title != "EN TRAMITACIÓN" or 
                               status_desc != "Pendiente de resolución")
            
            # Format the status information
            if is_status_changed:
                # Special formatting for changed status
                status_info = (
                    f"!!! STATUS CHANGE DETECTED !!!\n"
                    f"═══════════════════════════\n"
                    f"\n"
                    f"Last Access\n"
                    f"───────────\n"
                    f"Date: {current_datetime}\n"
                    f"\n"
                    f"New Visa Status\n"
                    f"══════════════\n"
                    f"Title: {status_title}\n"
                    f"Description: {status_desc}"
                )
                
                # Use the same history management for status changes
                status_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'visa_status.txt')
                
                # Prepare the new status entry with a timestamp for sorting
                new_entry = {
                    'timestamp': time.time(),
                    'datetime': current_datetime,
                    'content': status_info
                }
                
                # Read and parse existing entries if file exists
                entries = []
                if os.path.exists(status_file):
                    try:
                        with open(status_file, 'r', encoding='utf-8') as f:
                            content = f.read()
                            # Split content into individual status entries
                            sections = content.split('\n' + '='*50 + '\n')
                            for section in sections:
                                if section.strip():
                                    # Extract datetime from the entry
                                    date_line = [line for line in section.split('\n') 
                                               if line.strip().startswith('Date:')]
                                    if date_line:
                                        try:
                                            entry_datetime = date_line[0].split('Date:')[1].strip()
                                            entry_timestamp = time.mktime(time.strptime(
                                                entry_datetime, "%d-%m-%Y %H:%M:%S"))
                                            entries.append({
                                                'timestamp': entry_timestamp,
                                                'datetime': entry_datetime,
                                                'content': section.strip()
                                            })
                                        except:
                                            # If can't parse date, use a old timestamp
                                            entries.append({
                                                'timestamp': 0,
                                                'datetime': 'Unknown Date',
                                                'content': section.strip()
                                            })
                    except:
                        pass
                
                # Add new entry
                entries.append(new_entry)
                
                # Sort entries by timestamp (newest first)
                entries.sort(key=lambda x: x['timestamp'], reverse=True)
                
                # Write all entries to file with special formatting for status change
                with open(status_file, 'w', encoding='utf-8') as f:
                    for i, entry in enumerate(entries):
                        if i == 0:
                            f.write(entry['content'])  # First entry (newest)
                        else:
                            # Add separator and history header for first history entry
                            if i == 1:
                                f.write('\n\n' + '═'*50 + '\n')  # Special separator for status change
                                f.write('COMPLETE STATUS HISTORY (Newest to Oldest)\n')
                                f.write('═'*50 + '\n\n')
                            else:
                                f.write('\n\n' + '═'*50 + '\n\n')  # Special separator between history entries
                            f.write(entry['content'])
                
                # Special terminal display for changed status
                print("\n" + "╔" + "═"*70 + "╗")
                print("║" + "! ! !  VISA STATUS CHANGE DETECTED  ! ! !".center(70) + "║")
                print("╠" + "═"*70 + "╣")
                print("║" + " "*70 + "║")
                for line in status_info.split('\n'):
                    print("║ " + line.ljust(68) + " ║")
                print("║" + " "*70 + "║")
                print("╚" + "═"*70 + "╝\n")
                
                # Make a beep sound to alert user
                print('\a')
                
            else:
                # Regular formatting for default status
                status_info = (
                    f"Last Access\n"
                    f"───────────\n"
                    f"Date: {current_datetime}\n"
                    f"\n"
                    f"Visa Status\n"
                    f"───────────\n"
                    f"Title: {status_title}\n"
                    f"Description: {status_desc}"
                )
                
                # Write status to file, preserving complete history
                status_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'visa_status.txt')
                
                # Prepare the new status entry with a timestamp for sorting
                new_entry = {
                    'timestamp': time.time(),
                    'datetime': current_datetime,
                    'content': status_info
                }
                
                # Read and parse existing entries if file exists
                entries = []
                if os.path.exists(status_file):
                    try:
                        with open(status_file, 'r', encoding='utf-8') as f:
                            content = f.read()
                            # Split content into individual status entries
                            sections = content.split('\n' + '='*50 + '\n')
                            for section in sections:
                                if section.strip():
                                    # Extract datetime from the entry
                                    date_line = [line for line in section.split('\n') 
                                               if line.strip().startswith('Date:')]
                                    if date_line:
                                        try:
                                            entry_datetime = date_line[0].split('Date:')[1].strip()
                                            entry_timestamp = time.mktime(time.strptime(
                                                entry_datetime, "%d-%m-%Y %H:%M:%S"))
                                            entries.append({
                                                'timestamp': entry_timestamp,
                                                'datetime': entry_datetime,
                                                'content': section.strip()
                                            })
                                        except:
                                            # If can't parse date, use a old timestamp
                                            entries.append({
                                                'timestamp': 0,
                                                'datetime': 'Unknown Date',
                                                'content': section.strip()
                                            })
                    except:
                        pass
                
                # Add new entry
                entries.append(new_entry)
                
                # Sort entries by timestamp (newest first)
                entries.sort(key=lambda x: x['timestamp'], reverse=True)
                
                # Write all entries to file
                with open(status_file, 'w', encoding='utf-8') as f:
                    for i, entry in enumerate(entries):
                        if i == 0:
                            f.write(entry['content'])  # First entry (newest)
                        else:
                            # Add separator and history header for first history entry
                            if i == 1:
                                f.write('\n\n' + '='*50 + '\n')
                                f.write('COMPLETE STATUS HISTORY (Newest to Oldest)\n')
                                f.write('='*50 + '\n\n')
                            else:
                                f.write('\n\n' + '-'*50 + '\n\n')  # Separator between history entries
                            f.write(entry['content'])
                
                # Regular terminal display
                print("\n" + "╔" + "═"*50 + "╗")
                print("║" + "VISA APPLICATION STATUS".center(50) + "║")
                print("╠" + "═"*50 + "╣")
                print("║" + " "*50 + "║")
                for line in status_info.split('\n'):
                    print("║ " + line.ljust(48) + " ║")
                print("║" + " "*50 + "║")
                print("╚" + "═"*50 + "╝\n")
                
            # Close browser after getting status
            driver.quit()
            print("Browser closed after successful status retrieval.")
            sys.exit(0)  # Exit the script successfully
            
            return True
            
        print(f"Unexpected URL after submission: {current_url}")
        return False
    except Exception as e:
        print(f"Error while checking redirect: {str(e)}")
        return False

def setup_driver():
    # Setup Chrome driver
    options = webdriver.ChromeOptions()
    
    # Add headless mode for GitHub Actions
    if os.getenv('GITHUB_ACTIONS'):
        options.add_argument('--headless')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        print("Running in GitHub Actions mode (headless)")
    
    # On Windows, use the local chromedriver path
    # On Linux (GitHub Actions), use system chromedriver
    if os.name == 'nt':  # Windows
        service = Service('chromedriver/chromedriver-win64/chromedriver-win64/chromedriver.exe')
        driver = webdriver.Chrome(service=service, options=options)
    else:  # Linux/Mac
        # On GitHub Actions, chromedriver is automatically managed by selenium
        driver = webdriver.Chrome(options=options)
    
    return driver

def fill_form(driver, tramite_type, identifier, acceda_id, birth_year):
    try:
        wait = WebDriverWait(driver, 10)
        
        # Fill the basic form fields
        def fill_basic_fields():
            print("Filling basic form fields...")
            # Select trámite type (always VISADO)
            tramite_select = wait.until(EC.presence_of_element_located((By.ID, "infServicio")))
            select = Select(tramite_select)
            select.select_by_value("VISADO")
            # Verify the selection
            time.sleep(0.5)
            if tramite_select.get_attribute("value") != "VISADO":
                print("Retrying initial tramite type selection...")
                select.select_by_value("VISADO")
            
            # Fill identifier
            identifier_input = wait.until(EC.presence_of_element_located((By.ID, "txIdentificador")))
            identifier_input.clear()
            identifier_input.send_keys(identifier)
            
            # Fill Acceda ID if provided and if tramite_type is not PASAPORTE
            if acceda_id and tramite_type != "PASAPORTE":
                acceda_input = wait.until(EC.presence_of_element_located((By.ID, "txIdAcceda")))
                acceda_input.clear()
                acceda_input.send_keys(acceda_id)
            
            # Fill birth year
            birth_year_input = wait.until(EC.presence_of_element_located((By.ID, "txtFechaNacimiento")))
            birth_year_input.clear()
            birth_year_input.send_keys(birth_year)
            print("Basic fields filled successfully")
        
        # Fill the basic fields first
        fill_basic_fields()
        
        # Try to submit form with correct captcha
        max_attempts = 10
        for attempt in range(max_attempts):
            remaining_attempts = max_attempts - attempt
            print(f"\nAttempt {attempt + 1} of {max_attempts} ({remaining_attempts} attempts remaining)")
            
            # Get and fill captcha
            captcha_text = get_captcha_text(driver)
            if not captcha_text:
                if attempt < max_attempts - 1:
                    print("Could not read captcha clearly")
                    print(f"Retrying... ({remaining_attempts - 1} attempts remaining)")
                    time.sleep(1)
                continue
                
            print(f"Trying captcha: {captcha_text}")
            
            # Verify and refill all fields before submitting
            print("Verifying all fields...")
            
            # Always set tramite type to ensure it's VISADO
            tramite_select = wait.until(EC.presence_of_element_located((By.ID, "infServicio")))
            current_value = tramite_select.get_attribute("value")
            if not current_value or current_value != "VISADO":
                print("Setting tramite type to VISADO...")
                select = Select(tramite_select)
                select.select_by_value("VISADO")
                # Add a small delay to ensure the selection is registered
                time.sleep(0.5)
                # Verify the selection
                if tramite_select.get_attribute("value") != "VISADO":
                    print("Retrying tramite type selection...")
                    select.select_by_value("VISADO")
            
            # Make sure identifier is empty
            identifier_input = wait.until(EC.presence_of_element_located((By.ID, "txIdentificador")))
            if identifier_input.get_attribute("value"):
                print("Clearing identifier field...")
                identifier_input.clear()
            
            # Check and refill Acceda ID if needed
            if acceda_id and tramite_type != "PASAPORTE":
                acceda_input = wait.until(EC.presence_of_element_located((By.ID, "txIdAcceda")))
                if not acceda_input.get_attribute("value"):
                    print("Refilling Acceda ID...")
                    acceda_input.clear()
                    acceda_input.send_keys(acceda_id)
            
            # Check and refill birth year
            birth_year_input = wait.until(EC.presence_of_element_located((By.ID, "txtFechaNacimiento")))
            if not birth_year_input.get_attribute("value"):
                print("Refilling birth year...")
                birth_year_input.clear()
                birth_year_input.send_keys(birth_year)
            
            # Fill captcha last
            captcha_input = wait.until(EC.presence_of_element_located((By.ID, "imgcaptcha")))
            captcha_input.clear()
            captcha_input.send_keys(captcha_text)
            
            # Final verification of all fields
            print("Performing final field verification...")
            all_fields_filled = (
                tramite_select.get_attribute("value") and
                birth_year_input.get_attribute("value") and
                captcha_input.get_attribute("value")
            )  # Removed identifier from verification since it should be empty
            
            if tramite_type != "PASAPORTE" and acceda_id:
                all_fields_filled = all_fields_filled and acceda_input.get_attribute("value")
            
            if all_fields_filled:
                print("All fields verified, submitting form...")
                submit_button = wait.until(EC.element_to_be_clickable((By.ID, "imgVerSuTramite")))
                
                # Try to ensure the button is fully loaded and clickable
                time.sleep(1)
                
                try:
                    # Try using JavaScript click first as it might be more reliable
                    driver.execute_script("arguments[0].click();", submit_button)
                except:
                    try:
                        # Fall back to regular click if JavaScript click fails
                        submit_button.click()
                    except:
                        try:
                            # Last resort: try to submit the form directly
                            driver.execute_script("document.forms[0].submit();")
                        except Exception as e:
                            print(f"Error during form submission: {str(e)}")
                            return False
                            
                print("Form submitted, waiting for redirect...")
            else:
                print("Some fields are still empty, retrying...")
            
            # Check if submission was successful
            if check_success(driver):
                print("Successfully logged in!")
                return True
                
            # Check for captcha error
            if check_captcha_error(driver):
                print("Incorrect captcha, retrying...")
                if attempt < max_attempts - 1:
                    # Don't refresh, just wait a moment for the new captcha
                    time.sleep(1)
                continue
            
            # If we get here, there might be another error
            print("Form submission failed - checking for other errors...")
            return False
            
        print("\nAll 10 attempts exhausted. Could not successfully complete the process.")
        print("Please try running the script again.")
        return False
        
    except:
        print("Error in form fill process:")
        print(traceback.format_exc())
        return False

def main():
    driver = None
    try:
        driver = setup_driver()
        print("Accessing website...")
        driver.get("https://sutramiteconsular.maec.es/")
        
        # Form data - REPLACE WITH YOUR OWN VALUES
        # Get these from your visa application confirmation
        form_data = {
            'tramite_type': 'VISADO',  # Type of procedure (VISADO for visa)
            'identifier': '',  # Passport number (leave empty if not required)
            'acceda_id': 'YOUR_ACCEDA_ID',  # Your Acceda ID from confirmation email
            'birth_year': 'YYYY'  # Your birth year (4 digits)
        }
        
        print("\nStarting form submission process...")
        success = fill_form(
            driver,
            form_data['tramite_type'],
            form_data['identifier'],
            form_data['acceda_id'],
            form_data['birth_year']
        )
        
        if success:
            print("\nSuccessfully accessed the system!")
            print("You should now be at DatosConsulta.aspx")
            # Status will be retrieved and browser will close automatically
        else:
            print("\nFailed to access the system")
            # Close browser on failure
            if driver:
                print("\nClosing browser...")
                driver.quit()
            
    except:
        print("\nError in main execution:")
        print(traceback.format_exc())
        if driver:
            print("\nClosing browser...")
            driver.quit()

if __name__ == "__main__":
    main()