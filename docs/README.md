# SOCKS5 代理扫描系统

## 项目概述

基于 Python 的全球 SOCKS5 代理扫描系统，支持：
- 从 ASN 自动获取 CIDR 地址段
- 使用 Masscan 进行低速端口扫描
- 异步验证 SOCKS5 代理
- 定时任务自动执行
- 结果保存到文本文件

## 项目结构

```
proxy_scanner/
├── fetch_isp_asn_list.py    # ISP ASN 列表获取工具
├── isp_asn_list.txt         # ASN 列表（纯数字，每行一个）
├── isp_asn_list.json        # ASN 列表（带元数据）
├── scanner.py               # 主扫描程序（待开发）
├── config.json              # 配置文件（待开发）
├── asn_progress.json        # 任务进度追踪（待开发）
└── results/                 # 扫描结果目录
```

## 使用步骤

### 1. 获取 ISP ASN 列表

```bash
python3 fetch_isp_asn_list.py
```

数据源选项：
- **选项 1**: 仅主流 ISP（快速，约 30 个全球主要运营商）
- **选项 2**: 主流 ISP + CAIDA（推荐，约 1000-5000 个）
- **选项 3**: 所有数据源（较慢，可能超过 10000 个）

生成文件：
- `isp_asn_list.txt` - 纯文本格式，每行一个 ASN
- `isp_asn_list.json` - JSON 格式，包含元数据

### 2. 配置扫描任务（待开发）

编辑 `config.json` 配置扫描参数

### 3. 运行扫描任务（待开发）

```bash
python3 scanner.py
```

### 4. 设置定时任务（待开发）

使用 cron 设置定时执行

## 依赖安装

### 标准安装（需要 root 权限）

```bash
sudo ./install.sh
```

详见：[Ubuntu 标准安装指南](README_Ubuntu.md)

### 用户目录安装（无需 root 权限）

```bash
./install_userspace.sh
```

详见：[用户目录安装指南](README_Userspace.md)

## 数据源说明

- **CAIDA AS Rank**: 权威的 ASN 排名数据（需要网络访问）
- **PeeringDB**: 全球互联网交换点和运营商数据
- **BGPView**: BGP 路由数据（有速率限制）
- **手动整理**: 全球主要 ISP 种子列表

## 注意事项

⚠️ **法律合规**: 仅扫描有权限扫描的网络
⚠️ **速率控制**: 建议使用低速扫描，避免触发风控
⚠️ **资源管理**: 合理控制并发数量

## 开发计划

- [x] ASN 列表获取工具
- [ ] 主扫描程序
- [ ] 进度追踪系统
- [ ] 定时任务配置
- [ ] 结果管理和去重
