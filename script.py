from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.common.exceptions import TimeoutException
import os
import time

print("Старт")

# ---------- SETTINGS ----------
IMAGES_FOLDER = r"C:\Users\User\PycharmProjects\python script\images"
PROMPT_FILE = "prompt.txt"
GEMINI_URL = "https://gemini.google.com"
WAIT_TIMEOUT = 180
SUPPORTED_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")
# -----------------------------


def human_type(driver, element, text):
    driver.execute_script("""
        arguments[0].focus();
        const value = arguments[1];
        document.execCommand('insertText', false, value);
    """, element, text)


def get_image_files(folder):
    if not os.path.exists(folder):
        raise FileNotFoundError(f"Папка '{folder}' не найдена")

    files = []
    for name in os.listdir(folder):
        full_path = os.path.join(folder, name)
        if os.path.isfile(full_path) and name.lower().endswith(SUPPORTED_EXTENSIONS):
            files.append(os.path.abspath(full_path))

    if not files:
        raise FileNotFoundError(f"В папке '{folder}' нет изображений")

    files.sort()
    return files


def wait_for_input_area(driver, wait):
    return wait.until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "div.ql-editor"))
    )


def clear_input(input_area):
    input_area.send_keys(Keys.CONTROL, "a")
    input_area.send_keys(Keys.BACKSPACE)


def get_file_inputs(driver):
    return driver.find_elements(By.CSS_SELECTOR, "input[type='file']")


def safe_click(driver, element):
    try:
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", element)
        time.sleep(0.3)
        ActionChains(driver).move_to_element(element).pause(0.2).click(element).perform()
    except Exception:
        driver.execute_script("arguments[0].click();", element)


def click_tools(driver, wait):
    variants = [
        "//*[contains(text(),'Инструменты')]",
        "//*[contains(text(),'Tools')]",
    ]

    for xp in variants:
        try:
            el = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, xp))
            )
            safe_click(driver, el)
            return
        except Exception:
            pass

    raise Exception("Не удалось нажать 'Инструменты'")


def click_create_image(driver, wait):
    variants = [
        "//*[contains(text(),'Создать изображение')]",
        "//*[contains(text(),'Create image')]",
        "//*[contains(text(),'Создание изображений')]",
        "//*[contains(text(),'Image creation')]",
    ]

    for xp in variants:
        try:
            el = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, xp))
            )
            safe_click(driver, el)
            return
        except Exception:
            pass

    raise Exception("Не удалось нажать 'Создать изображение'")


def upload_image_directly(driver, image_path):
    file_inputs = get_file_inputs(driver)

    for file_input in file_inputs:
        try:
            driver.execute_script("""
                arguments[0].style.display = 'block';
                arguments[0].style.visibility = 'visible';
                arguments[0].style.opacity = 1;
                arguments[0].removeAttribute('hidden');
            """, file_input)
            file_input.send_keys(image_path)
            return True
        except Exception:
            pass

    return False


def click_attach_plus(driver, wait):
    selectors = [
        "uploader.upload-button",
        "uploader[class*='upload-button']",
    ]

    last_error = None

    for selector in selectors:
        try:
            plus_btn = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, selector))
            )

            safe_click(driver, plus_btn)
            return
        except Exception as e:
            last_error = e

    raise Exception(f"Не удалось нажать кнопку '+': {last_error}")


def click_upload_files(driver, wait):
    variants = [
        "//*[contains(text(),'Загрузить файлы')]",
        "//*[contains(text(),'Upload files')]",
        "//*[contains(text(),'Upload')]",
    ]

    for xp in variants:
        try:
            el = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, xp))
            )
            safe_click(driver, el)
            return
        except Exception:
            pass

    raise Exception("Не удалось нажать 'Загрузить файлы'")


def wait_for_file_input_after_click(driver, wait, old_count):
    def finder(d):
        inputs = d.find_elements(By.CSS_SELECTOR, "input[type='file']")
        if len(inputs) > old_count:
            return inputs[-1]
        if inputs:
            return inputs[-1]
        return False

    return wait.until(finder)


def wait_until_image_attached(driver, wait, old_count):
    attachment_selectors = [
        "img[src^='blob:']",
        "material-file-preview img",
        "div.attachment-container img",
        "img",
    ]

    def attached(d):
        for selector in attachment_selectors:
            try:
                elements = d.find_elements(By.CSS_SELECTOR, selector)
                if len(elements) > old_count:
                    return True
            except Exception:
                pass
        return False

    wait.until(attached)
    time.sleep(2)


def wait_for_new_generated_image(driver, wait, old_count):
    wait.until(
        lambda d: len(d.find_elements(By.CSS_SELECTOR, "img.loaded")) > old_count
    )
    time.sleep(2)


# Load common prompt
with open(PROMPT_FILE, "r", encoding="utf-8") as file:
    common_prompt = file.read().strip()

if not common_prompt:
    raise ValueError("Файл prompt.txt пустой")

print("Общий промпт загружен")

# Load images
image_files = get_image_files(IMAGES_FOLDER)
print(f"Найдено изображений: {len(image_files)}")

# Connect to the open Chrome with remote debugging
options = Options()
options.debugger_address = "127.0.0.1:9222"
driver = webdriver.Chrome(options=options)

print("Подключился")

# Go to Gemini
driver.get(GEMINI_URL)
print("Открыл Gemini")
time.sleep(5)

wait = WebDriverWait(driver, WAIT_TIMEOUT)

input_area = wait_for_input_area(driver, wait)
print("Поле ввода найдено")

for i, image_path in enumerate(image_files, start=1):
    image_name = os.path.basename(image_path)
    print(f"\n🟢 Обработка {i}/{len(image_files)}: {image_name}")

    try:
        input_area = wait_for_input_area(driver, wait)

        old_generated_images = driver.find_elements(By.CSS_SELECTOR, "img.loaded")
        old_generated_count = len(old_generated_images)

        old_any_images = driver.find_elements(By.CSS_SELECTOR, "img")
        old_any_count = len(old_any_images)

        old_file_inputs_count = len(get_file_inputs(driver))

        click_tools(driver, wait)
        print("Нажал 'Инструменты'")

        click_create_image(driver, wait)
        print("Нажал 'Создать изображение'")

        time.sleep(2)

        uploaded = upload_image_directly(driver, image_path)

        if uploaded:
            print(f"Фото загружено напрямую: {image_name}")
        else:
            print("Прямой input не найден, пробую через +")

            click_attach_plus(driver, wait)
            print("Нажал '+'")

            click_upload_files(driver, wait)
            print("Нажал 'Загрузить файлы'")

            file_input = wait_for_file_input_after_click(driver, wait, old_file_inputs_count)

            driver.execute_script("""
                arguments[0].style.display = 'block';
                arguments[0].style.visibility = 'visible';
                arguments[0].style.opacity = 1;
                arguments[0].removeAttribute('hidden');
            """, file_input)

            file_input.send_keys(image_path)
            print(f"Фото загружено через меню: {image_name}")

        wait_until_image_attached(driver, wait, old_any_count)
        print("Вложение появилось")

        input_area = wait_for_input_area(driver, wait)
        clear_input(input_area)
        human_type(driver, input_area, common_prompt)

        input_area.send_keys(Keys.RETURN)
        print("Промпт отправлен, ожидание генерации...")

        wait_for_new_generated_image(driver, wait, old_generated_count)

        images = driver.find_elements(By.CSS_SELECTOR, "img.loaded")
        image_element = images[-1]
        image_url = image_element.get_attribute("src")

        print(f"✅ Карточка готова для {image_name}")
        print(f"Image URL: {image_url}")

        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2)

    except TimeoutException:
        print(f"❌ Таймаут при обработке {image_name}")
    except Exception as e:
        print(f"❌ Error with {image_name}: {e}")

print("\n✅ Done.")