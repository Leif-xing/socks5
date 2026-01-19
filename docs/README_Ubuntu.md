# SOCKS5 代理扫描系统 - Ubuntu 部署指南

基于 ASN 的自动化代理扫描系统，支持定时任务、进度追踪、结果保存。

## 📋 系统要求

- **操作系统**: Ubuntu 20.04+ (或其他 Debian 系 Linux)
- **权限**: 需要 sudo/root 权限（用于安装 masscan 和设置 cron）
- **Python**: Python 3.8+
- **网络**: 稳定的互联网连接

## 🚀 快速开始

### 1. 下载并进入项目目录

```bash
cd /path/to/proxy_scanner
```

### 2. 运行安装脚本

```bash
sudo bash install.sh
```

安装脚本会自动完成：
- ✅ 安装系统依赖（masscan、python3 等）
- ✅ 创建 Python 虚拟环境
- ✅ 安装 Python 依赖包
- ✅ 创建必要的目录结构
- ✅ 设置文件权限

### 3. 配置系统

编辑配置文件：
```bash
nano config.json
```

重要配置项：
```json
{
  "scanner": {
    "rate": 10000,              // 扫描速率（packets/sec），建议 5000-20000
    "ports": [1080, 1081, ...]  // 要扫描的端口列表
  },
  "validator": {
    "check_url": "https://your-httpbin-service.com",  // 你的验证接口
    "workers": 100              // 验证并发数
  }
}
```

### 4. 准备 ASN 列表

如果还没有 ASN 列表，先运行：
```bash
source venv/bin/activate
python3 fetch_isp_asn_list.py
```

这会生成 `isp_asn_list.txt` 文件（已排除中国大陆 ASN）。

### 5. 测试运行

手动测试单次任务：
```bash
source venv/bin/activate
python3 scheduler.py --mode once
```

### 6. 设置定时任务

```bash
sudo bash setup_cron.sh
```

根据提示选择执行频率（推荐每小时一次）。

## 📁 项目结构

```
proxy_scanner/
├── config.json                  # 主配置文件
├── isp_asn_list.txt            # ASN 列表（510 个）
├── asn_progress.json           # 任务进度追踪（自动生成）
│
├── scheduler.py                 # 主调度器
├── asn_queue_manager.py        # ASN 队列管理
├── cidr_fetcher.py             # CIDR 获取模块
├── ubuntu_scanner.py           # Ubuntu 适配的扫描器
├── fetch_isp_asn_list.py       # ASN 列表获取工具
│
├── install.sh                   # 安装脚本
├── setup_cron.sh               # Cron 配置脚本
├── run_scheduler.sh            # Cron 任务脚本（自动生成）
│
├── cache/cidr/                 # CIDR 缓存目录
├── results/                    # 扫描和验证结果
├── logs/                       # 日志文件
└── temp/                       # 临时文件
```

## 🔧 核心模块说明

### 1. **scheduler.py** - 主调度器

负责协调整个扫描流程：
- 从队列获取下一个 ASN
- 获取 CIDR 地址段
- **智能拆分 CIDR 为多个 Part** ⭐
- **循环扫描每个 Part（支持断点续传）** ⭐
- 验证代理
- 保存结果和更新进度

运行模式：
```bash
# 单次模式（处理一个 ASN）
python3 scheduler.py --mode once

# 连续模式（处理多个 ASN）
python3 scheduler.py --mode continuous --max-tasks 10
```

**新特性**：
- 每个 ASN 自动拆分为多个 Part（默认每个 Part ≤ 20 万 IP）
- 每个 Part 单独扫描和验证
- 支持 Part 级别的断点续传
- 大 CIDR（如 /8）自动拆分为 /16 子网

### 2. **asn_queue_manager.py** - 任务队列管理

管理 ASN 扫描进度：
- 跟踪已完成/失败/跳过的 ASN
- **支持 ASN + Part 级别的进度追踪** ⭐
- 自动获取下一个待处理的 ASN
- 提供统计信息

查看进度：
```bash
python3 asn_queue_manager.py
```

**进度文件示例** (`asn_progress.json`):
```json
{
  "completed": ["3758", "7545"],
  "completed_parts": ["15169_part1", "15169_part2"],
  "asn_parts_status": {
    "15169": {
      "total_parts": 3,
      "completed_parts": [1, 2],
      "failed_parts": []
    }
  }
}
```

### 3. **cidr_fetcher.py** - CIDR 获取

从 ipinfo.io 或 BGPView 获取 ASN 的 CIDR 地址段：
- 自动缓存结果
- 支持多个数据源
- 失败重试机制

测试：
```bash
python3 cidr_fetcher.py 3758
```

### 3.5. **cidr_splitter.py** - CIDR 智能拆分 ⭐新增

智能拆分 CIDR 列表为多个 Part：
- 计算每个 CIDR 的 IP 数量
- 拆分大 CIDR（如 1.2.0.0/8 → 256 个 /16 子网）
- 合并小 CIDR（总数不超过配置的阈值）
- 生成 Part 文件和元数据

**拆分逻辑**：
```
如果单个 CIDR > 20 万 IP：
  → 拆分为 /16 子网（65,536 IP）
  → 每个子网单独处理

如果多个小 CIDR：
  → 累加到当前 Part
  → 总数不超过 20 万 IP
  → 超过则创建新 Part
```

测试：
```bash
python3 cidr_splitter.py 3758
```

**输出示例**：
```
cache/cidr/
├── asn3758.txt               # 原始 CIDR 列表
├── asn3758_part1.txt         # Part 1 (180,000 IP)
├── asn3758_part2.txt         # Part 2 (195,000 IP)
├── asn3758_part3.txt         # Part 3 (120,000 IP)
└── asn3758_parts_metadata.json  # 元数据
```

### 4. **ubuntu_scanner.py** - 扫描器

Ubuntu 适配的 Masscan 封装：
- 自动检测 masscan 路径
- 自动使用 sudo（如需要）
- 解析和保存扫描结果

## 📊 配置详解

### config.json 完整说明

```json
{
  "scanner": {
    "masscan_path": "/usr/bin/masscan",  // masscan 路径
    "rate": 5000,                        // 扫描速率（packets/sec）
    "ports": [1080, 1081, ...],          // 端口列表
    "timeout": 5,                        // 扫描超时
    "max_ips_per_part": 200000           // 每个 Part 的最大 IP 数量 ⭐新增
  },
  "asn": {
    "list_file": "isp_asn_list.txt",         // ASN 列表文件
    "progress_file": "asn_progress.json",    // 进度文件
    "cidr_cache_dir": "cache/cidr",          // CIDR 缓存目录
    "cidr_api_url": "https://ipinfo.io/AS{asn}",  // CIDR API
    "split_large_cidr": true,                // 是否拆分大 CIDR ⭐新增
    "cidr_split_prefix": 16                  // 拆分为 /16 子网 ⭐新增
  },
  "validator": {
    "check_url": "https://your-api.com",  // 验证接口 URL
    "timeout": 10,                        // 验证超时
    "workers": 30,                        // 并发数（降低适配低配 VPS）
    "fast_mode": true,                    // 快速模式
    "skip_anonymity": true                // 跳过匿名度检测
  },
  "output": {
    "result_dir": "results",   // 结果目录
    "log_dir": "logs",         // 日志目录
    "temp_dir": "temp"         // 临时目录
  },
  "performance": {
    "low_memory_mode": true,           // 低内存模式 ⭐新增
    "memory_threshold_percent": 85     // 内存阈值 ⭐新增
  }
}
```

### 扫描速率和拆分参数建议

根据你的 VPS 配置选择：

#### **低配 VPS（0.5 CPU + 512 MB 内存）** - 如 Claw Cloud

| 参数 | 推荐值 | 说明 |
|------|--------|------|
| `rate` | 5,000 | 扫描速率（packets/sec） |
| `max_ips_per_part` | 200,000 | 每 Part 最多 20 万 IP |
| `workers` | 30 | 验证并发数 |
| 单 Part 时长 | ~12-15 分钟 | 估算 |
| 内存占用 | ~250-300 MB | 安全范围 |

#### **中配 VPS（1 CPU + 1 GB 内存）**

| 参数 | 推荐值 | 说明 |
|------|--------|------|
| `rate` | 10,000 | 扫描速率 |
| `max_ips_per_part` | 500,000 | 每 Part 最多 50 万 IP |
| `workers` | 100 | 验证并发数 |
| 单 Part 时长 | ~18-20 分钟 | 估算 |

#### **高配 VPS（2+ CPU + 2+ GB 内存）**

| 参数 | 推荐值 | 说明 |
|------|--------|------|
| `rate` | 20,000-50,000 | 扫描速率 |
| `max_ips_per_part` | 1,000,000 | 每 Part 最多 100 万 IP |
| `workers` | 200 | 验证并发数 |

**注意**: 
- 设置过高可能触发 ISP 风控！
- 低配 VPS 建议启用 Swap（1GB）
- `cidr_split_prefix` 保持 16（/16 子网）

## ⏰ 定时任务管理

### 查看 Cron 任务

```bash
sudo crontab -l
```

### 编辑 Cron 任务

```bash
sudo crontab -e
```

### 查看实时日志

```bash
# 查看今天的日志
tail -f logs/cron_$(date +%Y%m%d).log

# 查看调度器日志
tail -f logs/scheduler_$(date +%Y%m%d).log
```

### 停止定时任务

```bash
sudo crontab -e
# 注释掉或删除相关行
```

## 📈 监控和维护

### 查看任务进度

```bash
source venv/bin/activate
python3 asn_queue_manager.py
```

输出示例：
```
统计信息:
  total: 510
  completed: 45
  failed: 2
  skipped: 0
  remaining: 463
  progress_percentage: 8.82%
```

### 查看扫描结果

```bash
# 查看所有结果文件
ls -lh results/

# 查看某个 ASN 的验证结果
cat results/validated_3758_*.txt
```

### 重置失败的任务

编辑 `asn_progress.json`，或使用 Python：

```python
from asn_queue_manager import ASNQueueManager
manager = ASNQueueManager('isp_asn_list.txt', 'asn_progress.json')
manager.reset_failed()  # 重置失败的 ASN
```

### 日志管理

定期清理旧日志：
```bash
# 删除 7 天前的日志
find logs/ -name "*.log" -mtime +7 -delete
```

## 🔌 集成你的验证接口

在 `scheduler.py` 的 `validate_proxies` 方法中集成你的验证逻辑：

```python
def verify_single_proxy(proxy: str) -> Optional[str]:
    """验证单个代理"""
    try:
        # 替换为你的验证接口
        response = requests.get(
            'https://your-api.com/verify',
            params={'proxy': proxy},
            timeout=timeout
        )
        
        if response.json().get('valid'):
            return proxy
    except:
        pass
    
    return None
```

## 🐛 常见问题

### 1. Masscan 权限问题

**错误**: `Operation not permitted`

**解决**:
```bash
# 方法 1: 给 masscan 设置 capabilities
sudo setcap cap_net_raw,cap_net_admin,cap_net_bind_service+eip /usr/bin/masscan

# 方法 2: 使用 sudo 运行调度器
sudo -E env PATH=$PATH bash -c 'source venv/bin/activate && python3 scheduler.py --mode once'
```

### 2. CIDR 获取失败

**可能原因**:
- ipinfo.io 访问受限
- ASN 没有已知的 CIDR

**解决**: 系统会自动尝试 BGPView 作为备用源

### 3. 验证速度慢

**优化方案**:
- 增加 `workers` 配置（100-500）
- 启用 `fast_mode: true`
- 启用 `skip_anonymity: true`

### 4. 磁盘空间不足

定期清理：
```bash
# 清理临时文件
rm -rf temp/*

# 清理缓存（慎用，会重新获取 CIDR）
rm -rf cache/cidr/*

# 压缩旧结果
tar -czf results_backup_$(date +%Y%m%d).tar.gz results/
```

## 📝 最佳实践

### 1. 分阶段运行

```bash
# 第一阶段：测试 5 个 ASN
python3 scheduler.py --mode continuous --max-tasks 5

# 第二阶段：正式运行
sudo bash setup_cron.sh
```

### 2. 监控系统资源

```bash
# 查看 CPU 和内存
htop

# 查看网络流量
iftop

# 查看磁盘使用
df -h
```

### 3. 备份重要文件

定期备份：
- `isp_asn_list.txt` - ASN 列表
- `asn_progress.json` - 进度文件
- `results/` - 扫描结果

### 4. 结果去重

```bash
# 合并所有验证结果并去重
cat results/validated_*.txt | sort -u > all_proxies_unique.txt
```

## 🔄 更新和升级

### 更新代码

```bash
git pull origin main

# 重新安装依赖
source venv/bin/activate
pip3 install -r requirements.txt
```

### 重置进度（重新开始）

```bash
# 备份旧进度
cp asn_progress.json asn_progress_backup.json

# 删除进度文件
rm asn_progress.json

# 下次运行会自动创建新的进度文件
```

## 📞 技术支持

如有问题，检查日志文件：
- `logs/scheduler_*.log` - 主调度器日志
- `logs/cron_*.log` - Cron 执行日志

## 📄 许可证

本项目仅供学习和研究使用，请遵守当地法律法规。

---

## 🎯 CIDR 拆分功能详解

### 为什么需要拆分？

某些大型 ISP 的 ASN 可能拥有数百万甚至上千万 IP：
- **问题 1**：单次扫描时间过长（可能数小时）
- **问题 2**：中断后需要从头开始
- **问题 3**：低配 VPS 内存不足（OOM）
- **问题 4**：难以并行处理

### 拆分策略

#### 场景 A：大 CIDR（如 1.2.0.0/8）

```
原始 CIDR: 1.2.0.0/8 (16,777,216 IP)

拆分为 /16 子网:
  1.2.0.0/16   (65,536 IP)
  1.3.0.0/16   (65,536 IP)
  ...
  1.255.0.0/16 (65,536 IP)
  共 256 个子网

合并到 Part 文件（每 Part ≤ 20 万 IP）:
  Part 1: 1.2.0.0/16 到 1.4.0.0/16 (3 个 /16 = 196,608 IP)
  Part 2: 1.5.0.0/16 到 1.7.0.0/16 (3 个 /16 = 196,608 IP)
  ...
  共 86 个 Part
```

#### 场景 B：多个小 CIDR

```
CIDR 列表:
  203.0.113.0/24  (256 IP)
  198.51.100.0/24 (256 IP)
  192.0.2.0/23    (512 IP)
  ...

合并策略:
  累加到 Part 1，直到接近 20 万 IP
  超过则创建 Part 2
```

### 断点续传示例

```
ASN 15169 (Google) 拆分为 5 个 Part:
  Part 1: ✅ 已完成（180,000 IP，发现 120 个代理）
  Part 2: ✅ 已完成（195,000 IP，发现 85 个代理）
  Part 3: ❌ 失败（网络中断）
  Part 4: ⏳ 待处理
  Part 5: ⏳ 待处理

下次运行:
  自动跳过 Part 1、2
  从 Part 3 继续
```

### 查看拆分详情

```bash
# 查看某个 ASN 的拆分元数据
cat cache/cidr/asn15169_parts_metadata.json
```

输出：
```json
{
  "asn": "15169",
  "total_parts": 5,
  "parts": [
    {
      "part_id": 1,
      "file": "asn15169_part1.txt",
      "cidr_count": 42,
      "ip_count": 180000
    },
    ...
  ],
  "total_ips": 895000,
  "total_cidrs": 158
}
```

---

## 📈 预期结果

### 扫描时长估算

**配置**: 20 万 IP/Part，5000 packets/sec，7 个端口

| ASN IP 总数 | Part 数量 | 单 ASN 时长 | 说明 |
|------------|----------|------------|------|
| < 20 万 | 1 | ~15 分钟 | 小型 ISP |
| 50 万 | 3 | ~45 分钟 | 中型 ISP |
| 100 万 | 5 | ~1.5 小时 | 大型 ISP |
| 500 万 | 25 | ~6-7 小时 | 超大型 ISP |

### 整体进度

- **ASN 总数**: 510 个
- **每小时执行**: 1 个 ASN
- **预计总耗时**: 510+ 小时（约 21-30 天）
- **结果格式**: `ip:port`（纯文本）

### 结果文件

```
results/
├── scan_3758_part1_20260118_143025.txt       # 扫描结果
├── validated_3758_part1_20260118_143520.txt  # 验证结果
├── scan_3758_part2_20260118_144030.txt
├── validated_3758_part2_20260118_144525.txt
└── ...
```

**祝扫描愉快！** 🚀
