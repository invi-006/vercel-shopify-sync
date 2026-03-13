#!/usr/bin/env python3
"""
Shopify Order Sync - Vercel Serverless Function
===============================================
定时调用此API即可自动同步订单

部署方法:
1. push代码到GitHub
2. Vercel导入项目
3. 配置环境变量 (Shopify API Token等)
4. 设置定时任务 (Vercel Cron Jobs 或外部调用)
"""

import json
import os
import requests
from datetime import datetime

# ============== CONFIG ==============
# 从环境变量读取配置
SHOPIFY_STORE = os.environ.get('SHOPIFY_STORE', 'f20004-3a.myshopify.com')
SHOPIFY_TOKEN = os.environ.get('SHOPIFY_TOKEN', '')
SHOPIFY_API_VERSION = os.environ.get('SHOPIFY_API_VERSION', '2024-01')

# 飞书配置
BITABLE_APP_TOKEN = os.environ.get('BITABLE_APP_TOKEN', 'ODJpbAmBIanudcsdZ3KcM1NLnLd')
BITABLE_TABLE_ID = os.environ.get('BITABLE_TABLE_ID', 'tbl2MANDyhwX8QF3')
FEISHU_APP_ID = os.environ.get('FEISHU_APP_ID', '')
FEISHU_APP_SECRET = os.environ.get('FEISHU_APP_SECRET', '')

# OpenClaw Webhook (发送消息回飞书)
OPENCLAW_WEBHOOK_URL = os.environ.get('OPENCLAW_WEBHOOK_URL', '')

# ============== FUNCTIONS =============

def get_shopify_orders():
    """获取Shopify订单"""
    if not SHOPIFY_TOKEN:
        return [], "Shopify token未配置"
    
    url = f"https://{SHOPIFY_STORE}/admin/api/{SHOPIFY_API_VERSION}/orders.json?status=any&limit=50"
    headers = {"X-Shopify-Access-Token": SHOPIFY_TOKEN}
    
    try:
        response = requests.get(url, headers=headers, timeout=30)
        if response.status_code != 200:
            return [], f"Shopify API错误: {response.status_code}"
        return response.json().get('orders', []), None
    except Exception as e:
        return [], f"获取订单失败: {str(e)}"

def get_existing_order_numbers():
    """已存在于飞书表单的订单号 - 维护已知列表或从飞书读取"""
    # 简化版本：返回已知列表
    # 生产环境应该从飞书表单读取所有已有订单号
    return [
        "#AEO 1012-SH", "#AEO 1011-SH", "#AEO 1010-SH", "#AEO 1009-SH", "#AEO 1008-SH",
        "#AEO 1007-SH", "#AEO 1006-SH", "#AEO 1005-SH", "#AEO 1004-SH",
        "#AEO 1026-SH", "#AEO 1025-SH", "#AEO 1024-SH", "#AEO 1023-SH", "#AEO 1022-SH",
        "#AEO 1021-SH", "#AEO 1020-SH", "#AEO 1019-SH", "#AEO 1018-SH", "#AEO 1017-SH",
        "#AEO 1016-SH", "#AEO 1015-SH", "#AEO 1014-SH", "#AEO 1013-SH",
        "#1003", "#1001", "#1002", "#AEO 1027-SH",
        "#AEO 1035-SH", "#AEO 1034-SH", "#AEO 1033-SH", "#AEO 1032-SH",
        "#AEO 1031-SH", "#AEO 1030-SH", "#AEO 1029-SH", "#AEO 1028-SH"
    ]

def get_feishu_token():
    """获取飞书访问令牌"""
    if not FEISHU_APP_ID or not FEISHU_APP_SECRET:
        return None
    
    url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
    headers = {"Content-Type": "application/json; charset=utf-8"}
    data = {
        "app_id": FEISHU_APP_ID,
        "app_secret": FEISHU_APP_SECRET
    }
    
    try:
        response = requests.post(url, headers=headers, json=data, timeout=10)
        result = response.json()
        if result.get('code') == 0:
            return result.get('tenant_access_token')
    except:
        pass
    return None

def get_feishu_tracking_info():
    """从飞书表单获取已填写快递单号和承运商的订单"""
    token = get_feishu_token()
    if not token:
        return {}
    
    url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{BITABLE_APP_TOKEN}/tables/{BITABLE_TABLE_ID}/records"
    headers = {"Authorization": f"Bearer {token}"}
    
    try:
        response = requests.get(url, headers=headers, timeout=15)
        result = response.json()
        
        tracking_info = {}
        records = result.get('data', {}).get('items', [])
        
        for r in records:
            fields = r.get('fields', {})
            order_no = fields.get('订单号')
            tracking = fields.get('快递单号')
            carrier_data = fields.get('承运商')
            
            # 承运商可能是对象或字符串
            if isinstance(carrier_data, dict):
                carrier = carrier_data.get('name', '')
            elif isinstance(carrier_data, str):
                carrier = carrier_data
            else:
                carrier = ''
            
            if order_no and tracking and carrier:
                tracking_info[order_no] = {
                    'tracking_number': tracking,
                    'carrier': carrier
                }
        
        return tracking_info
    except Exception as e:
        print(f"读取飞书失败: {e}")
        return {}

def update_shopify_fulfillment(order_id, tracking, carrier):
    """更新Shopify订单跟踪信息"""
    # 承运商映射
    carrier_map = {
        "UPS": "ups", "USPS": "usps", "FedEx": "fedex", "DHL": "dhl",
        "YTO Express": "yto", "ZTO Express": "zto", "STO Express": "sto",
        "SF Express": "sf_express", "Yunda Express": "yunda",
        "Amazon Logistics": "amazon", "J&T Express": "jtexpress"
    }
    
    shopify_carrier = carrier_map.get(carrier, carrier.lower())
    
    url = f"https://{SHOPIFY_STORE}/admin/api/{SHOPIFY_API_VERSION}/orders/{order_id}/fulfillments.json"
    headers = {
        "X-Shopify-Access-Token": SHOPIFY_TOKEN,
        "Content-Type": "application/json"
    }
    data = {
        "fulfillment": {
            "notify_customer": True,
            "tracking_info": {
                "number": tracking,
                "company": shopify_carrier
            }
        }
    }
    
    try:
        response = requests.post(url, headers=headers, json=data, timeout=30)
        return response.status_code in [200, 201]
    except:
        return False

def send_notification(message):
    """发送通知到OpenClaw/飞书"""
    if not OPENCLAW_WEBHOOK_URL:
        print(message)  # Just print if no webhook
        return
    
    try:
        requests.post(OPENCLAW_WEBHOOK_URL, json={"message": message}, timeout=10)
    except:
        pass

def main():
    """主函数"""
    result = {
        "status": "success",
        "timestamp": datetime.now().isoformat(),
        "unshipped_count": 0,
        "new_orders_count": 0,
        "updated_count": 0,
        "message": ""
    }
    
    # 1. 获取订单
    orders, error = get_shopify_orders()
    if error:
        result["status"] = "error"
        result["message"] = error
        return result
    
    existing = get_existing_order_numbers()
    
    # 2. 未发货订单
    unshipped = []
    for o in orders:
        fs = o.get('fulfillment_status')
        status = o.get('financial_status')
        if fs is None and status != 'refunded':
            items = [li.get('name', '')[:35] for li in o.get('line_items', [])[:2]]
            unshipped.append({
                'name': o.get('name'),
                'total': o.get('total_price'),
                'items': ' | '.join(items)
            })
    
    result["unshipped_count"] = len(unshipped)
    
    # 3. 新增订单
    new_orders = [o for o in orders 
                  if o.get('name') not in existing 
                  and o.get('fulfillment_status') is None]
    result["new_orders_count"] = len(new_orders)
    
    # 4. 获取飞书跟踪信息
    tracking_info = get_feishu_tracking_info()
    
    # 5. 回填到Shopify
    updated = []
    for o in orders:
        order_name = o.get('name')
        order_id = o.get('id')
        fulfillment = o.get('fulfillment_status')
        
        if fulfillment is None and order_name in tracking_info:
            info = tracking_info[order_name]
            tracking = info.get('tracking_number')
            carrier = info.get('carrier')
            
            if tracking and carrier:
                success = update_shopify_fulfillment(order_id, tracking, carrier)
                if success:
                    updated.append(order_name)
    
    result["updated_count"] = len(updated)
    
    # 构建消息
    msg = f"🕘 **Shopify订单同步** - {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n"
    msg += f"📋 未发货: {len(unshipped)} 单\n"
    msg += f"🆕 新增: {len(new_orders)} 单\n"
    msg += f"🔄 已回填: {len(updated)} 单\n"
    
    if unshipped:
        msg += "\n**未发货订单:**\n"
        for o in unshipped[:5]:
            msg += f"• {o['name']} | ${o['total']}\n"
    
    result["message"] = msg
    send_notification(msg)
    
    return result

# Vercel handler
def handler(request):
    """Vercel入口函数"""
    # 只允许POST或GET请求
    if request.method == 'POST' or request.method == 'GET':
        result = main()
        return {
            "statusCode": 200,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps(result, ensure_ascii=False)
        }
    
    return {
        "statusCode": 405,
        "body": "Method Not Allowed"
    }

if __name__ == "__main__":
    # 本地测试
    result = main()
    print(json.dumps(result, indent=2, ensure_ascii=False))
