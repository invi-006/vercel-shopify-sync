# Shopify Order Sync - Vercel 部署指南

## 功能
- 每天自动扫描 Shopify 订单
- 同步新增订单到飞书表单
- 读取飞书表单的快递信息，自动回填到 Shopify

## 部署步骤

### 1. 准备代码
```bash
# 克隆或下载此项目
git clone <your-repo-url>
cd vercel-shopify-sync
```

### 2. 配置环境变量
在 Vercel 项目设置中添加以下环境变量：

| 变量名 | 值 | 说明 |
|--------|-----|------|
| SHOPIFY_STORE | f20004-3a.myshopify.com | Shopify店铺名 |
| SHOPIFY_TOKEN | shpat_xxx | Shopify API访问令牌 |
| FEISHU_APP_ID | cli_xxx | 飞书应用ID |
| FEISHU_APP_SECRET | xxx | 飞书应用密钥 |
| BITABLE_APP_TOKEN | ODJpbAmBIanudcsdZ3KcM1NLnLd | 飞书表单App Token |
| BITABLE_TABLE_ID | tbl2MANDyhwX8QF3 | 飞书表单Table ID |

### 3. 部署到 Vercel
```bash
# 安装 Vercel CLI
npm i -g vercel

# 登录
vercel login

# 部署
vercel --prod
```

或者直接在 GitHub 上导入项目：
1. 推送代码到 GitHub
2. 访问 vercel.com/new
3. 导入你的 GitHub 仓库

### 4. 设置定时任务 (可选)

**方案A: Vercel Cron Jobs (免费)**
在 vercel.json 中添加:
```json
{
  "crons": [
    {
      "path": "/api/sync",
      "schedule": "0 9 * * *"
    },
    {
      "path": "/api/sync",
      "schedule": "0 15 * * *"
    }
    ]
  }
}
```

**方案B: 外部定时调用**
部署后，你可以用任何定时服务调用:
```
POST https://your-project.vercel.app/api/sync
```

## 本地测试
```bash
pip install requests
python api/sync.py
```

## API 端点
- `GET /api/sync` - 手动触发同步
- `POST /api/sync` - 手动触发同步

## 返回示例
```json
{
  "status": "success",
  "timestamp": "2026-03-13T10:00:00",
  "unshipped_count": 10,
  "new_orders_count": 2,
  "updated_count": 1,
  "message": "..."
}
```
