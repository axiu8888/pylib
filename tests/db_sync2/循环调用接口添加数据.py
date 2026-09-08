import requests

# 疾病数据列表
disease_list = [
    "急性ST段抬高型心肌梗死（STEMI）",
    "急性非ST段抬高型心肌梗死（NSTEMI）",
    "陈旧性心肌梗死",
    "缺血性心肌病",
    "阵发性室上性心动过速",
    "心房扑动",
    "室性早搏",
    "室性心动过速",
    "心室颤动",
    "心室扑动",
    "窦性心动过缓",
    "窦性心动过速",
    "病态窦房结综合征",
    "长QT间期综合征",
    "急性心力衰竭",
    "急性失代偿性心力衰竭",
    "右心衰竭",
    "心源性休克",
    "主动脉瓣关闭不全",
    "三尖瓣关闭不全",
    "感染性心内膜炎",
    "扩张型心肌病",
    "肥厚型心肌病",
    "限制型心肌病",
    "致心律失常性右室心肌病",
    "应激性心肌病",
    "心肌炎",
    "急性心包炎",
    "心包积液",
    "缩窄性心包炎",
    "主动脉瘤",
    "肺动脉栓塞",
    "肾动脉狭窄"
]

# API配置
url = "http://192.168.1.198/support/api/disease/dict"
token = "eyJhbGciOiJIUzUxMiJ9.eyJvcmdJZCI6IjFiMDc3ZmIxYzZhODRkM2ZhMTU3OGVhODdkOTJjNzY3Iiwicm9vdE9yZ0lkIjoiMWIwNzdmYjFjNmE4NGQzZmExNTc4ZWE4N2Q5MmM3NjciLCJpc0FkbWluIjpmYWxzZSwidXNlclR5cGUiOiJ1c2VyIiwianRpIjoiZjk0ODE2ZjZlMjJlNGI0M2I4YTQ5Yzc1ZDZlYjg3NWYiLCJzdWIiOiI3MDI0YWVjZDBiNDc2YTRiMDY2N2Q4YzdjODMxMjc2NCIsImlzcyI6ImhzcmciLCJpYXQiOjE3NzcyODE2NTUsImV4cCI6MTc3Nzg4NjQ1NX0.ziGkX9AVJPs0zYZWLdI1ZlJmU0quDr95oGFSJL3x01k7_cfdbHxDXA5jr1bG5BypHgZRPwfI64RQq_oLn3ocRQ"

# 设置请求头
headers = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {token}"
}

# 循环添加疾病
success_count = 0
fail_count = 0

for disease_name in disease_list:
    try:
        # 构造请求body
        body = {"name": disease_name}
        
        # 发送POST请求
        response = requests.post(url, json=body, headers=headers)
        
        # 检查响应状态
        if response.status_code == 200:
            result = response.json()
            print(f"✓ 成功添加: {disease_name}")
            success_count += 1
        else:
            print(f"✗ 失败: {disease_name} - HTTP状态码: {response.status_code}")
            print(f"  响应内容: {response.text}")
            fail_count += 1
            
    except Exception as e:
        print(f"✗ 异常: {disease_name} - {str(e)}")
        fail_count += 1

# 输出统计信息
print("\n" + "="*50)
print(f"添加完成!")
print(f"成功: {success_count} 条")
print(f"失败: {fail_count} 条")
print(f"总计: {len(disease_list)} 条")
print("="*50)