# 用户目录安装指南（精简版 Ubuntu VPS）

适用于没有 root 权限或需要将所有软件安装在用户目录的场景。

## 快速安装

```bash
# 1. 进入项目目录
cd ~/proxy_scheduler

# 2. 运行安装脚本
chmod +x install_userspace.sh
./install_userspace.sh

# 3. 重新加载环境变量
source ~/.bashrc

# 4. 验证安装
masscan --version
python3 --version
```

## 安装内容

脚本会自动安装以下组件到 `~/homebrew` 目录：

- **Homebrew**: Linux 包管理器
- **Python 3.12**: Python 解释器
- **wget**: 下载工具
- **libpcap**: 网络抓包库
- **Masscan**: 端口扫描工具

## 目录结构

```
~/
├── homebrew/              # Homebrew 安装目录
│   ├── bin/              # 可执行文件
│   ├── opt/              # 软件包
│   └── lib/              # 库文件
└── proxy_scheduler/       # 项目目录
    ├── venv/             # Python 虚拟环境
    ├── cache/            # 缓存目录
    ├── results/          # 扫描结果
    ├── logs/             # 日志文件
    └── temp/             # 临时文件
```

## 配置说明

### 自动配置

安装脚本会自动：
1. 更新 `config.json` 中的 `masscan_path` 为实际路径
2. 设置 `~/.bashrc` 环境变量
3. 创建必要的目录结构

### 环境变量

安装后会在 `~/.bashrc` 中添加：

```bash
# Homebrew
export PATH="$HOME/homebrew/bin:$PATH"

# libpcap
export LD_LIBRARY_PATH="$(brew --prefix libpcap)/lib:$LD_LIBRARY_PATH"
```

## 运行测试

```bash
# 激活虚拟环境
source venv/bin/activate

# 测试运行一次
python3 scheduler.py --mode once

# 查看日志
tail -f logs/cron_$(date +%Y%m%d).log
```

## 设置定时任务

```bash
# 运行 cron 设置脚本
chmod +x setup_cron_userspace.sh
./setup_cron_userspace.sh

# 查看 crontab
crontab -l

# 编辑 crontab
crontab -e
```

## 手动安装命令（参考）

如果需要手动安装，可以使用以下命令：

```bash
# 安装 Homebrew
mkdir ~/homebrew && curl -L https://github.com/Homebrew/brew/tarball/master | tar xz --strip 1 -C ~/homebrew

# 设置 PATH
echo 'export PATH="$HOME/homebrew/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc

# 安装软件包
brew install python@3.12
brew install wget
brew install masscan
brew install libpcap

# 设置 libpcap
echo 'export LD_LIBRARY_PATH="$(brew --prefix libpcap)/lib:$LD_LIBRARY_PATH"' >> ~/.bashrc
source ~/.bashrc

# 验证安装
masscan --version
```

## 常见问题

### Q: Masscan 提示找不到 libpcap

**A:** 确保设置了 `LD_LIBRARY_PATH`：

```bash
export LD_LIBRARY_PATH="$(brew --prefix libpcap)/lib:$LD_LIBRARY_PATH"
# 或者
export LD_LIBRARY_PATH="$HOME/homebrew/opt/libpcap/lib:$LD_LIBRARY_PATH"
```

### Q: 如何卸载

**A:** 删除安装目录：

```bash
rm -rf ~/homebrew
rm -rf ~/proxy_scheduler/venv
```

然后编辑 `~/.bashrc` 删除相关环境变量。

### Q: Cron 任务不执行

**A:** 检查以下几点：

1. 确认 crontab 已设置：`crontab -l`
2. 检查日志文件：`tail -f logs/cron_*.log`
3. 手动运行脚本测试：`./run_scheduler.sh`
4. 确认环境变量在脚本中正确设置

### Q: 如何更新软件

**A:** 使用 Homebrew 更新：

```bash
brew update
brew upgrade masscan
brew upgrade python@3.12
```

## 与标准安装的区别

| 项目 | 标准安装 (install.sh) | 用户目录安装 (install_userspace.sh) |
|------|----------------------|-------------------------------------|
| 权限 | 需要 sudo | 无需 sudo |
| 安装位置 | /usr/bin, /usr/lib | ~/homebrew |
| 包管理 | apt | Homebrew |
| 适用场景 | 有 root 权限的 VPS | 精简版/受限的 VPS |

## 性能说明

用户目录安装与系统级安装在性能上无明显差异，但需要注意：

- 确保 `~/` 有足够的磁盘空间（建议至少 2GB）
- Homebrew 首次安装较慢，请耐心等待
- 后续使用与标准安装完全相同

## 相关文档

- [标准安装指南](README_Ubuntu.md)
- [配置文件说明](config_examples.md)
- [项目主文档](README.md)
