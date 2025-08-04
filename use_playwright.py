import json
import asyncio
from datetime import datetime

from bs4 import BeautifulSoup
from playwright.async_api import async_playwright, expect
from bs4.element import Tag

async def context_add_cookies(context):
    """
    添加 cookies 到浏览器上下文
    """
    with open("cookies.json", "r", encoding="utf-8") as f:
        cookies = json.load(f)

        # 如果没有指定或指定错误的 sameSite 则删除 sameSite 元素
        for cookie in cookies:
            cookie['sameSite'] = {
                'strict': 'Strict', 
                'Lax': 'lax', 
                'none': 'None'
            }.get(cookie['sameSite'])
            if cookie['sameSite'] not in ['strict', 'lax', 'none']:
                del cookie['sameSite']

        await context.add_cookies(cookies)

def search_data(soup):
    # 找出相关信息
    time_element = soup.find("time")
    if not isinstance(time_element, Tag):
        return None
    publish_time = time_element.get("datetime")
    x_url = "https://x.com"
    time_parent = time_element.find_parent()
    if not isinstance(time_parent, Tag):
        return None
    publish_href = time_parent.get("href")
    if not isinstance(publish_href, str):
        return None
    publish_url = x_url + publish_href
    # 推文是否有正文
    tweetText = soup.find("div", attrs={"data-testid": "tweetText"})
    publish_content = tweetText.get_text() if tweetText else ""
    # 是否有图片
    tweetPhoto = soup.find("div", attrs={"data-testid": "tweetPhoto"})
    publish_images = [img.get("src") for img in tweetPhoto.find_all("img")] if tweetPhoto else []
    author = soup.find("div", attrs={"data-testid": "User-Name"}).find_all('span')[0].get_text()
    author += soup.find("div", attrs={"data-testid": "User-Name"}).find_all('span')[-2].get_text()
    return {
        "publish_time": publish_time,
        "publish_url": publish_url,
        "publish_content": publish_content,
        "publish_images": publish_images,
        "author": author
    }

async def get_illustration(context, url):
    current_task = asyncio.current_task()
    if current_task is None:
        raise RuntimeError("当前没有运行中的异步任务。")
    
    async_name = current_task.get_name()

    await context_add_cookies(context)

    # 在当前的浏览器上下文中创建一个新的标签页
    page = await context.new_page()
    # 导航到指定的 URL
    await page.goto(url)

    for x in range(3):  # 假设获取三次，大概 3 * 4 = 12 条
        # 等待 article 出现
        await expect(page.locator('article').nth(0)).to_be_visible(timeout=10e6)

        # 获取 article 数量，不能直接遍历 article 
        # 因为采用“删除法”获取推文，直接遍历会导致元素对应错误。
        article_count = await page.locator('article').count()

        # 遍历每一条推文
        for y in range(article_count):

            print(f"{async_name} ->", "=" * 30)
            print(f"{async_name} -> 第 {x} 次循环，({y + 1}/{article_count})")

            try:
                article = page.locator("article").first
                soup = BeautifulSoup(await article.inner_html(), "lxml")  

                # 简单判断是否为广告
                if 'style="text-overflow: unset;">Ad</span>' in str(soup):
                    raise ValueError("这条推文是广告。")

                # 找出相关信息
                data = search_data(soup)
                if data is None:
                    raise ValueError("无法找到相关信息。")

                # 输出信息
                publish_time = datetime.strptime(data["publish_time"], "%Y-%m-%dT%H:%M:%S.%fZ")
                print(f"{async_name} ->",publish_time.strftime("%Y年%m月%d日 %H:%M:%S"))
                print(f"{async_name} ->", "发布者：",data["author"])
                print(f"{async_name} ->", "推文地址：", data["publish_url"])

                print(f"{async_name} ->", "推文内容：", data["publish_content"])
                print(f"{async_name} ->", "推文图片：", data["publish_images"])

            except ValueError as e:
                print(f"{async_name} -> 第 {x} 次循环，({y + 1}/{article_count})推文获取出错：", str(e))

            # 删除推文，以找下一条
            await article.locator("xpath=../../..").first.evaluate("(element) => element.remove()")

            # 等待一会儿,避免请求过快被 Twitter 限制或触发反爬虫机制
            await asyncio.sleep(1)


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()

        await asyncio.gather(
            get_illustration(context, 'https://x.com/mafumuffin'),
            get_illustration(context, 'https://x.com/unko_koedame'),
            get_illustration(context, 'https://x.com/maple926')
        )


if __name__ == '__main__':
    asyncio.run(main())
