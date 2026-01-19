# SOCKS5 代理扫描系统

基于 Python 的全球 SOCKS5 代理扫描系统

## 项目结构

```
proxy_scheduler/
├── config/                  # 配置文件目录
│   ├── config.json         # 主配置文件
│   ├── isp_asn_list.txt    # ASN 列表
│   ├── isp_asn_list.json   # ASN 列表（带元数据）
│   └── asn_progress.json   # 任务进度追踪
├── scripts/                 # Python 脚本目录
│   ├── scheduler.py        # 主调度器
│   ├── asn_queue_manager.py
│   ├── cidr_fetcher.py
│   ├── cidr_splitter.py
│   ├── ubuntu_scanner.py
│   └── fetch_isp_asn_list.py
├── shell/                   # Shell 脚本目录
│   ├── install.sh          # 标准安装脚本
│   ├── install_userspace.sh # 用户目录安装脚本
│   ├── setup_cron.sh
│   ├── setup_cron_userspace.sh
│   ├── setup_cron_random.sh
│   └── run_scheduler_random.sh
├── docs/                    # 文档目录
│   ├── README_Ubuntu.md
│   ├── README_Userspace.md
│   └── config_examples.md
├── cache/                   # 缓存目录
│   └── cidr/
├── results/                 # 扫描结果目录
│   ├── scan/
│   └── validate/
├── logs/                    # 日志目录
└── temp/                    # 临时文件目录
```

## 快速开始

### 1. 安装

**标准安装（需要 root 权限）：**
```bash
sudo ./shell/install.sh
```

**用户目录安装（无需 root 权限）：**
```bash
./shell/install_userspace.sh
```

详细安装说明：
- [Ubuntu 标准安装指南](docs/README_Ubuntu.md)
- [用户目录安装指南](docs/README_Userspace.md)

### 2. 获取 ASN 列表

```bash
python3 scripts/fetch_isp_asn_list.py
```

### 3. 运行扫描

**交互模式（测试单个 ASN）：**
```bash
python3 scripts/scheduler.py -i 209
python3 scripts/scheduler.py -i as13335
```

**自动模式（从队列获取）：**
```bash
python3 scripts/scheduler.py --mode once
```

### 4. 设置定时任务

**随机间隔模式（推荐）：**
```bash
./shell/setup_cron_random.sh start
./shell/setup_cron_random.sh status
./shell/setup_cron_random.sh stop
```

## 功能特性

- ✅ 自动从 ASN 获取 CIDR 地址段
- ✅ 使用 Masscan 进行低速端口扫描
- ✅ 异步验证 SOCKS5 代理
- ✅ 断点续传支持
- ✅ 随机延时（3级：扫描后/Part间/ASN间）
- ✅ 交互模式测试单个 ASN
- ✅ 定时任务管理（启动/停止/状态）
- ✅ 智能分片（支持 100万 IP/part）
- ✅ 结果分类存储（scan/validate）

## 配置说明

主配置文件：`config/config.json`

**关键配置：**
- 扫描速率：5000 包/秒（推荐保持）
- 扫描端口：1080（SOCKS5 默认端口）
- Part 大小：1000000 IP（100万）
- 随机延时：
  - 扫描后：3-5 秒
  - Part 间：5-8 分钟
  - ASN 间：20-30 分钟

详见：[配置文件示例](docs/config_examples.md)

## 使用示例

### 测试单个 ASN
```bash
# Cloudflare
python3 scripts/scheduler.py -i 13335

# CenturyLink
python3 scripts/scheduler.py -i as209
```

### 启动自动扫描
```bash
# 启动
./shell/setup_cron_random.sh start

# 查看日志
tail -f logs/cron_$(date +%Y%m%d).log

# 查看状态
./shell/setup_cron_random.sh status

# 停止
./shell/setup_cron_random.sh stop
```

## 输出文件

**扫描结果：**
```
results/scan/as209_part1_1080.txt
results/scan/as209_part2_1080.txt
```

**验证结果：**
```
results/validate/as209_part1_1080.txt
results/validate/as209_part2_1080.txt
```

## 注意事项

⚠️ **法律合规**: 仅扫描有权限扫描的网络  
⚠️ **速率控制**: 建议使用低速扫描，避免触发风控  
⚠️ **资源管理**: 合理控制并发数量  
⚠️ **随机延时**: 启用随机延时降低被识别风险

## 相关文档

- [Ubuntu 标准安装](docs/README_Ubuntu.md)
- [用户目录安装](docs/README_Userspace.md)
- [配置文件说明](docs/config_examples.md)

## 技术支持

如有问题，请检查：
1. 配置文件路径是否正确
2. 日志文件：`logs/scheduler_YYYYMMDD.log`
3. 进度文件：`config/asn_progress.json`
