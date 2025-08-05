import time
import re
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import numpy as np
from difflib import SequenceMatcher

URL = "https://nextjs-web-tau-beige.vercel.app/"

def get_clickable_elements(driver):
    """OMNI Parser: Extract all clickable elements from the website"""
    print("🔍 OMNI Parser: Analyzing website structure...")
    soup = BeautifulSoup(driver.page_source, 'html.parser')
    elements = []
    nav_selectors = ['nav', '[role="navigation"]', '.nav', '.navbar', 'header', 'footer']
    for selector in nav_selectors:
        for element in soup.select(selector):
            for link in element.find_all('a', href=True):
                text = link.get_text(strip=True)
                if text:
                    elements.append({
                        'label': text,
                        'selector': f"a[href='{link['href']}']",
                        'type': 'navigation',
                        'confidence': 0.9
                    })
    for button in soup.find_all('button'):
        text = button.get_text(strip=True)
        if text:
            elements.append({
                'label': text,
                'selector': f"button:contains('{text}')",
                'type': 'button',
                'confidence': 0.8
            })
    for element in soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6']):
        text = element.get_text(strip=True)
        if text:
            elements.append({
                'label': text,
                'selector': f"{element.name}:contains('{text}')",
                'type': 'heading',
                'confidence': 0.7
            })
    print(f"✅ OMNI Parser found {len(elements)} elements")
    return elements

def calculate_similarity(text1, text2):
    return SequenceMatcher(None, text1.lower(), text2.lower()).ratio()

def find_best_matches(user_input, elements, top_k=3):
    """Return top_k best matches, prefer exact and navigation links"""
    query = user_input.strip().lower()
    scored = []
    for element in elements:
        label = element['label'].strip().lower()
        base_similarity = calculate_similarity(query, label)
        exact = 1.0 if query == label else 0.0
        nav_bonus = 0.2 if element['type'] == 'navigation' else 0.0
        total = base_similarity + nav_bonus + exact
        scored.append((total, exact, nav_bonus, element))
    # Prefer exact, then navigation, then similarity
    scored.sort(key=lambda x: (x[1], x[2], x[0]), reverse=True)
    return [x[3] for x in scored[:top_k]]

def chatbot_click_action(driver, user_input, elements):
    print(f"🤖 AI Processing: {user_input}")
    matches = find_best_matches(user_input, elements, top_k=3)
    best_match = matches[0] if matches else None
    if not best_match or calculate_similarity(user_input, best_match['label']) < 0.3:
        print("❌ No good match found. Try being more specific.")
        if matches:
            print("Did you mean:")
            for idx, m in enumerate(matches):
                print(f"  {idx+1}. {m['label']} ({m['type']})")
        return False
    # If multiple close matches, ask user to clarify
    if len(matches) > 1 and calculate_similarity(user_input, best_match['label']) < 0.95:
        print("Multiple close matches found:")
        for idx, m in enumerate(matches):
            print(f"  {idx+1}. {m['label']} ({m['type']})")
        try:
            choice = int(input("Select option (1/2/3 or 0 to cancel): "))
            if choice < 1 or choice > len(matches):
                print("Cancelled.")
                return False
            best_match = matches[choice-1]
        except Exception:
            print("Invalid input. Cancelled.")
            return False
    print(f"🚀 Selenium: Navigating to '{best_match['label']}'")
    selectors_to_try = []
    if best_match['selector'].startswith('a['):
        selectors_to_try.append(('css', best_match['selector']))
    selectors_to_try.append(('xpath', f"//*[contains(text(), '{best_match['label']}')]"))
    for selector_type, selector in selectors_to_try:
        try:
            if selector_type == 'xpath':
                element = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, selector))
                )
            else:
                element = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                )
            driver.execute_script("arguments[0].scrollIntoView(true);", element)
            time.sleep(0.5)
            element.click()
            print(f"✅ Successfully clicked: {best_match['label']}")
            time.sleep(1)
            return True
        except Exception as e:
            continue
    print(f"❌ Could not click element: {best_match['label']}")
    return False

def list_available_sections(elements):
    print("📋 Available sections:")
    navigation = [e for e in elements if e['type'] == 'navigation']
    buttons = [e for e in elements if e['type'] == 'button']
    headings = [e for e in elements if e['type'] == 'heading']
    if navigation:
        print("🔗 Navigation:")
        for element in navigation[:5]:
            print(f"  • {element['label']}")
    if buttons:
        print("🔘 Buttons:")
        for element in buttons[:5]:
            print(f"  • {element['label']}")
    if headings:
        print("📝 Content:")
        for element in headings[:5]:
            print(f"  • {element['label']}")

def get_form_values_from_user():
    """
    Always prompt the user for name, email, phone number, and message.
    """
    form_values = {}
    form_values['name'] = input('Enter your name: ').strip()
    form_values['email'] = input('Enter your email: ').strip()
    form_values['phone'] = input('Enter your phone number: ').strip()
    form_values['message'] = input('Enter your message: ').strip()
    return form_values


def fill_contact_form(driver, form_values):
    """
    Attempts to fill the contact form with the given values using Selenium.
    Assumes fields are labeled as 'name', 'email', 'phone', 'message' (case-insensitive, partial match).
    """
    print(f"📝 Filling contact form with: {form_values}")
    try:
        name_input = driver.find_element(By.XPATH, "//input[contains(translate(@name, 'NAME', 'name'), 'name') or contains(translate(@id, 'NAME', 'name'), 'name') or contains(translate(@placeholder, 'NAME', 'name'), 'name')]")
        email_input = driver.find_element(By.XPATH, "//input[contains(translate(@name, 'EMAIL', 'email'), 'email') or contains(translate(@id, 'EMAIL', 'email'), 'email') or contains(translate(@placeholder, 'EMAIL', 'email'), 'email')]")
        phone_input = driver.find_element(By.XPATH, "//input[contains(translate(@name, 'PHONE', 'phone'), 'phone') or contains(translate(@id, 'PHONE', 'phone'), 'phone') or contains(translate(@placeholder, 'PHONE', 'phone'), 'phone')]")
        message_input = driver.find_element(By.XPATH, "//textarea[contains(translate(@name, 'MESSAGE', 'message'), 'message') or contains(translate(@id, 'MESSAGE', 'message'), 'message') or contains(translate(@placeholder, 'MESSAGE', 'message'), 'message')]")
        name_input.clear()
        name_input.send_keys(form_values['name'])
        email_input.clear()
        email_input.send_keys(form_values['email'])
        phone_input.clear()
        phone_input.send_keys(form_values['phone'])
        message_input.clear()
        message_input.send_keys(form_values['message'])
        submit_btn = driver.find_element(By.XPATH, "//button[contains(translate(text(), 'SUBMIT', 'submit'), 'submit') or contains(translate(@type, 'SUBMIT', 'submit'), 'submit')]")
        submit_btn.click()
        print("✅ Contact form submitted!")
        return True
    except Exception as e:
        print(f"❌ Could not fill/submit the contact form: {e}")
        return False

def main():
    print("=" * 50)
    print("🤖 Simple Prototype Chatbot")
    print("Features: RAG + OMNI Parser + Selenium + AI")
    print("=" * 50)
    print("Commands:")
    print("- Type natural language to navigate")
    print("- Type 'list' to see available sections")
    print("- Type 'exit' to quit")
    print("=" * 50)
    driver = webdriver.Chrome()
    driver.get(URL)
    time.sleep(3)
    elements = get_clickable_elements(driver)
    while True:
        try:
            query = input("\nYou: ").strip()
            if query.lower() in ["exit", "quit"]:
                print("👋 Goodbye!")
                break
            if query.lower() == "list":
                list_available_sections(elements)
                continue
            if not query:
                continue
            # Always refresh elements in case page changed
            elements = get_clickable_elements(driver)
            # Check for form fill intent
            if ("fill" in query.lower() and ("form" in query.lower() or "contact" in query.lower())):
                # Try to navigate to contact section first
                contact_matches = [e for e in elements if 'contact' in e['label'].lower()]
                if contact_matches:
                    chatbot_click_action(driver, contact_matches[0]['label'], elements)
                    time.sleep(1)
                    elements = get_clickable_elements(driver)
                form_values = get_form_values_from_user()
                success = fill_contact_form(driver, form_values)
                if success:
                    print("✅ Form fill completed!")
                else:
                    print("❌ Form fill failed")
                continue
            success = chatbot_click_action(driver, query, elements)
            if success:
                print("✅ Navigation completed!")
            else:
                print("❌ Navigation failed")
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {str(e)}")
    driver.quit()

if __name__ == "__main__":
    main() 