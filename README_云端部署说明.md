# 牛股雷达 - 云端公开只读版（第一阶段）

## 文件说明
- `app.py`：原有本地管理员程序，先保留，不覆盖。
- `app_public.py`：公开只读网站入口。
- `data_service.py`：Supabase 只读数据服务。
- `requirements.txt`：运行依赖。
- `.gitignore`：避免误上传本地数据库和密钥。

## Supabase 表
需要存在：
- `public.daily_quotes`
- `public.candidate_uploads`

公开端只读取以下字段：
- daily_quotes：code, trade_date, name, open, high, low, close, pct_chg, volume, amount, turnover, vol_ratio
- candidate_uploads：trade_date, code, name, uploaded_pct

公开端不读取 `source_file`。

## 本地测试
1. 安装依赖：
   `python -m pip install -r requirements.txt`
2. 在项目目录建立 `.streamlit/secrets.toml`，内容如下（填入自己的项目 URL 和 anon/publishable key）：

   SUPABASE_URL = "https://你的项目ID.supabase.co"
   SUPABASE_ANON_KEY = "你的 anon/publishable key"

3. 启动：
   `python -m streamlit run app_public.py`

## Streamlit Community Cloud
部署入口文件选择 `app_public.py`。
在 App Settings -> Secrets 中设置：
SUPABASE_URL = "https://你的项目ID.supabase.co"
SUPABASE_ANON_KEY = "你的 anon/publishable key"

严禁将 service_role / secret key 放入公开网站、GitHub 或此配置。

## 安全检查
Supabase RLS 必须保持开启；anon 角色只允许 SELECT。公开端代码不包含写入操作。
公开前请确认候选股名单确实可以公开展示，并确认上传到个人云服务符合公司 IT / 数据管理政策。
