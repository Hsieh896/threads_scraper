import re
from playwright.sync_api import Playwright, sync_playwright, expect
import asyncio
from playwright.async_api import async_playwright
import requests
import base64
import os
def convert_url_to_base64(img_url: str) -> str:
                            
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    response = requests.get(img_url, headers=headers)
    
    if response.status_code == 200:
        # 二進位轉Base64
        base64_str = base64.b64encode(response.content).decode('utf-8')
        return f"{base64_str}"
    else:
        print(f"下載失敗，HTTP 狀態碼：{response.status_code}")
        return None
def run(playwright: Playwright) -> None:
    browser = playwright.chromium.launch(headless=False)
    context = browser.new_context(storage_state="auth.json")
    page = context.new_page()
    page.goto("https://www.threads.com/")
    # with page.expect_popup() as page1_info:
    #    page.get_by_role("link", name="+ Threads").click()
    # page = page1_info.value
    # page.get_by_role("button", name="Instagram 使用 Instagram 帳號繼續").click()
    # page.get_by_role("button", name="關閉").click()
    target_selector = "div[data-pressable-container='true']"
    post_divs = page.locator(target_selector).all()

    page.wait_for_selector(target_selector, timeout=10000)
    page.wait_for_timeout(2000)
    html = """
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>threads貼文</title>
            <style>

            * {
                box-sizing: border-box;
            }

            body {
                background: #000;
                color: #e7e9ea;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Helvetica Neue",
                            "PingFang TC", "Microsoft JhengHei", sans-serif;
                margin: 0;
                padding: 24px 0;
            }

            /* 貼文容器：模擬 threads 置中單欄 feed */
            .post {
                display: flex;
                flex-wrap: wrap;
                align-items: flex-start;
                max-width: 620px;
                margin: 0 auto;
                padding: 16px 20px;
                border-bottom: 1px solid #262626;
                gap: 12px;
            }

            /* 頭像：排到最前面，圓形 */
            .post .head_pic {
                order: -1;
                width: 42px;
                height: 42px;
                min-width: 42px;
                border-radius: 50%;
                object-fit: cover;
                flex: 0 0 42px;
            }

            /* 貼文文字 */
            .post p {
                order: 0;
                flex: 1 1 auto;
                min-width: 0;
                margin: 4px 0 0 0;
                font-size: 15px;
                line-height: 1.45;
                white-space: pre-wrap;
                word-break: break-word;
                color: #e7e9ea;
            }

            /* 內文圖片（非頭像）：排在文字下方，並用左邊距對齊文字（頭像寬42 + gap12 = 54） */
            .post img:not(.head_pic) {
                order: 1;
                flex: 0 0 100%;
                max-width: 100%;
                margin-left: 54px;
                width: calc(100% - 54px);
                margin-top: 8px;
                border-radius: 12px;
                object-fit: cover;
                display: block;
            }

            /* 手機寬度時，圖片滿版顯示 */
            @media (max-width: 480px) {
                .post {
                    padding: 14px 12px;
                }
                .post img:not(.head_pic) {
                    margin-left: 0;
                    width: 100%;
                }
            }

            /* hover 效果，模擬可點擊卡片 */
            .post:hover {
                background: #0a0a0a;
                cursor: pointer;
            }
            </style>
        </head>
        <body>
        """
    again = False
    seen_post = []
    number = 0
    while number < 500:
        for post in post_divs:
            again = False
            try:
                text = post.inner_text()
                print(text)
                block = f"""
                            <div class="post">
                                <p>{text}</p>  
                            """
                for text_check in seen_post:
                        if text_check==text:
                            again = True
                            break
                if again:
                    continue
                seen_post.append(text)
                imgs = post.locator("img").all()
                img_urls = []
                for img in imgs:
                    src = img.get_attribute("src")
                    if src and ("scontent" in src or "cdn" in src):
                        if "150*150" in src:
                            head_pic = src
                            continue
                        width = img.evaluate("el => el.naturalWidth")
                        height = img.evaluate("el => el.naturalHeight")
    
                        if width == 150 and height == 150:   # 過濾掉 150x150 的圖片
                            head_pic = src
                            continue
                        img_urls.append(src)
                if head_pic:
                    head_pic_base64_result = convert_url_to_base64(head_pic)
                if head_pic_base64_result:
                    block += f'<img class="head_pic" src="data:image/jpeg;base64,{head_pic_base64_result}"/>'
    
                # 測試範例
                for img_url in img_urls:
                    base64_result = convert_url_to_base64(img_url)
                    if base64_result:
                        block += f'<img src="data:image/jpeg;base64,{base64_result}"/>'
    
                block += "</div>"
                html += block
                print("===============================")
                print(f"已抓取 {number+1} 篇貼文")
                print("===============================")
                number+=1
            except Exception as e:
                print(f"錯誤，沒抓到此篇貼文 {e}")
                page.keyboard.press("PageDown")
                page.evaluate("window.scrollBy(0, 2000)")
                page.wait_for_timeout(2000)
                post_divs = page.locator(target_selector).all()
                continue
        page.keyboard.press("PageDown")
        page.evaluate("window.scrollBy(0, 1000)")
        page.wait_for_timeout(2000)
        post_divs = page.locator(target_selector).all()

    # ---------------------
    context.close()
    browser.close()
    html += """
        </body>
        </html>
        """
    with open("threads0904-2.html", "w", encoding="utf-8") as f:
        f.write(html)

with sync_playwright() as playwright:
    run(playwright)