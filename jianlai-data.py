import os
import time
import re
import csv
from playwright.sync_api import sync_playwright
from PIL import Image, ImageEnhance
import pytesseract

# --- 基础配置 ---
os.environ['TESSDATA_PREFIX'] = '/opt/homebrew/share/tessdata/'
URL = "https://m.v.qq.com/x/m/play?cid=mzc00200xxpsogl&vid=j4101ouc4ve"

# 1. 自动定位“下载”文件夹并创建工作目录
DOWNLOADS_DIR = os.path.expanduser("~/Downloads")
WORK_DIR = os.path.join(DOWNLOADS_DIR, "剑来热度监控")
SCREENSHOT_DIR = os.path.join(WORK_DIR, "截图库")
CSV_PATH = os.path.join(WORK_DIR, "热度记录表.csv")

# 确保文件夹存在
os.makedirs(SCREENSHOT_DIR, exist_ok=True)


def record_task():
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    current_time_str = time.strftime("%Y-%m-%d %H:%M:%S")
    screenshot_name = f"heat_{timestamp}.png"
    screenshot_path = os.path.join(SCREENSHOT_DIR, screenshot_name)

    print(f"[{current_time_str}] 正在执行定时抓取任务...")

    with sync_playwright() as p:
        try:
            # 手机版模拟配置
            iphone_config = p.devices['iPhone 14 Pro']
            iphone_config['device_scale_factor'] = 3
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(**iphone_config, locale="zh-CN")
            page = context.new_page()

            page.goto(URL, wait_until="domcontentloaded", timeout=60000)
            time.sleep(10)  # 确保动态数值加载

            # 截取首屏图
            page.screenshot(path=screenshot_path)
            browser.close()

            # --- OCR 识别热度值 ---
            img = Image.open(screenshot_path).convert('L')
            img = ImageEnhance.Contrast(img).enhance(3.5)
            raw_text = pytesseract.image_to_string(img, lang='chi_sim+eng', config='--psm 6')
            clean_text = re.sub(r'\s+', '', raw_text)

            # 锁定“热度”前的数字
            match = re.search(r'(\d+)热度', clean_text)
            heat_val = match.group(1) if match else "未抓到数字"

            # --- 写入 CSV 表格 ---
            file_exists = os.path.isfile(CSV_PATH)
            with open(CSV_PATH, 'a', encoding='utf-8-sig', newline='') as f:
                writer = csv.writer(f)
                if not file_exists:
                    writer.writerow(['时间', '热度值', '对应截图文件名'])
                writer.writerow([current_time_str, heat_val, screenshot_name])

            print(f"✅ 记录成功！热度: {heat_val} | 截图: {screenshot_name}")

        except Exception as e:
            print(f"❌ 本次任务出错: {e}")


if __name__ == "__main__":
    print(f"🚀 监控已启动！数据将保存在: {WORK_DIR}")
    print("程序将每隔 10 分钟自动运行一次，请保持窗口开启。")

    while True:
        record_task()
        # 等待 600 秒 (10 分钟)
        time.sleep(600)