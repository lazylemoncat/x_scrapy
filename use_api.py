import json
from dataclasses import dataclass

import requests
from dotenv import dotenv_values

"""
x v2 api
free 每月阅读100个帖子
basic 每月阅读10k个帖子
pro 每月阅读1m个帖子
"""
@dataclass
class EnvConfig:
    api_key: str
    api_secret: str
    api_url: str
    bearer_token: str

env = dotenv_values(".env")
envConfig = EnvConfig(
    api_key=env.get("api_key") or "",
    api_secret=env.get("api_secret") or "",
    api_url=env.get("api_url") or "",
    bearer_token=env.get("bearer_token") or "",
)

def search_user_id(username):
    print(f"--- 查询用户 '{username}' 的ID ---")
    user_url, user_params = create_url(username)
    user_response = connect_to_endpoint(user_url, user_params)
    target_id = user_response['data']['id']
    return target_id

def create_url(username):
    """
    通过用户名获取用户的ID
    """
    # 用户查询端点
    url = "https://api.twitter.com/2/users/by/username/{}".format(username)
    params = {"user.fields": "id,name,username"} # 请求id, name, username字段
    return url, params

def connect_to_endpoint(url, params):
    """
    发送请求到指定的 API 端点并处理响应
    """
    headers = {
        "Authorization": f"Bearer {envConfig.bearer_token}"
    }
    response = requests.request("GET", url, headers=headers, params=params)
    print(f"请求URL: {response.url}")
    print(f"响应状态码: {response.status_code}")
    if response.status_code != 200:
        raise Exception(
            f"请求返回错误: {response.status_code} {response.text}"
        )
    return response.json()

def create_user_timeline_url(user_id):
    """
    使用用户ID创建查询其最新推文的URL
    """
    # 用户时间线端点
    url = "https://api.twitter.com/2/users/{}/tweets".format(user_id)
    # 查询参数：我们只需要5条推文，并且需要推文的文本、创建时间和作者ID
    params = {
        "max_results": 5,
        "tweet.fields": "created_at,author_id,text,public_metrics" # 指定需要返回的推文字段
    }
    return url, params

def main():
    target_username = "acdmma_"
    target_id = "1118652262392455168"
    if target_id is None:
        target_id = search_user_id(target_username)
        print(f"用户 '{target_username}' 的ID是: {target_id}")
    
    # 使用用户ID查询最新推文
    timeline_url, timeline_params = create_user_timeline_url(target_id)
    json_response = connect_to_endpoint(timeline_url, timeline_params)
    
    # 打印结果
    print("\n--- 查询结果 ---")
    print(json.dumps(json_response, indent=4, sort_keys=True))
    

if __name__ == "__main__":
    main()