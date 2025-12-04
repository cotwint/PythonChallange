## 二维码生成器
基于 CustomTkinter 构建的现代化桌面端二维码工具集，支持二维码创建、美化、解码、历史记录追踪及配置持久化功能。
### 环境要求
Python 3.11 及以上版本
uv（Python 轻量包管理工具）
pyzbar/zbar 系统依赖（需参考对应操作系统的官方文档安装）
### 环境搭建
```bash
uv sync
```

### 运行
```bash
uv run qrcode-generator
```

### Test
```bash
uv run pytest
```

### 功能
-支持多类型数据模板：URL、文本、WiFi、电子名片（vCard）、邮件、短信、电话、地理信息
-可自定义纠错等级与二维码尺寸
-支持从文件或剪贴板解码二维码
-历史记录管理（含收藏、搜索、清理功能）
-设置页面（支持主题切换、输出目录自定义）
-导出尺寸滑动调节杆，可实时调整二维码像素大小

### 项目结构
```
src/qrcode_generator/
├── app.py             
├── beautify.py        
├── config.py          
├── decoder.py        
├── generator.py       
├── history.py        
├── templates.py      
├── utils.py           
└── __main__.py        
```
持久化文件（历史记录 / 配置）存储在 data/ 目录下，生成的二维码文件默认输出至 output/ 目录。
