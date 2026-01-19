#!/usr/bin/env python3
"""Ubuntu 适配的 Masscan 扫描器"""

import os
import sys
import json
import time
import subprocess
import shutil
import logging
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime

from logger_config import get_logger


class UbuntuMasscanScanner:
    """Ubuntu 系统的 Masscan 扫描器"""
    
    def __init__(self, config: dict):
        """初始化扫描器
        
        Args:
            config: 配置字典
        """
        self.config = config
        self.masscan_path = config['scanner']['masscan_path']
        self.rate = config['scanner']['rate']
        self.default_ports = config['scanner']['ports']
        self.timeout = config['scanner']['timeout']
        self.logger = get_logger(__name__)
        
        self.temp_dir = Path(config['output']['temp_dir'])
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        
        # 验证 masscan 是否可用
        self._check_masscan()
    
    def _check_masscan(self):
        """检查 masscan 是否安装并可用"""
        # 尝试从 PATH 中查找
        masscan_in_path = shutil.which(self.masscan_path)
        if masscan_in_path:
            self.masscan_path = os.path.abspath(masscan_in_path)
            self.logger.info(f"使用 masscan: {self.masscan_path}")
        elif os.path.exists(self.masscan_path):
            self.masscan_path = os.path.abspath(self.masscan_path)
            self.logger.info(f"使用 masscan: {self.masscan_path}")
        else:
            raise FileNotFoundError(
                f"Masscan 未找到。\n"
                f"请安装: brew install masscan (用户目录)\n"
                f"或: sudo apt install masscan (系统)\n"
                f"或在配置中指定正确的路径"
            )
        
        # 检查是否可执行
        try:
            result = subprocess.run(
                [self.masscan_path, '--version'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                version = result.stdout.strip().split('\n')[0]
                self.logger.info(f"Masscan 版本: {version}")
            else:
                self.logger.warning(f"Masscan 可能需要 root 权限运行")
        except subprocess.TimeoutExpired:
            self.logger.warning("Masscan 版本检查超时")
        except Exception as e:
            self.logger.warning(f"Masscan 检查失败: {e}")
    
    def scan_cidr_file(self, cidr_file: Path, asn: str, ports: List[int] = None) -> Optional[Path]:
        """扫描 CIDR 文件
        
        Args:
            cidr_file: CIDR 文件路径
            asn: ASN 号码
            ports: 端口列表，默认使用配置中的端口
            
        Returns:
            扫描结果文件路径，失败返回 None
        """
        if not cidr_file.exists():
            self.logger.error(f"CIDR 文件不存在: {cidr_file}")
            return None
        
        # 读取 CIDR 数量
        with open(cidr_file, 'r') as f:
            cidr_count = len([line for line in f if line.strip()])
        
        if cidr_count == 0:
            self.logger.error(f"CIDR 文件为空")
            return None
        
        # 使用配置中的端口
        if ports is None:
            ports = self.default_ports
        
        # 准备输出文件
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = self.temp_dir / f"scan_{asn}_{timestamp}.json"
        
        # 构建 masscan 命令
        ports_str = ','.join(map(str, ports))
        
        cmd = [
            self.masscan_path,
            '-iL', str(cidr_file),
            '-p', ports_str,
            '--rate', str(self.rate),
            '-oJ', str(output_file),
            '--wait', str(self.timeout)
        ]
        
        print(f"\n{'='*70}")
        self.logger.info(f"开始扫描 ASN {asn}")
        self.logger.info(f"CIDR 地址段: {cidr_count} 个")
        self.logger.info(f"扫描端口: {ports_str}")
        self.logger.info(f"扫描速率: {self.rate} packets/sec")
        self.logger.info(f"输出文件: {output_file}")
        print(f"{'='*70}\n")
        
        # 非 root 用户始终使用 sudo，并使用绝对路径
        if os.geteuid() != 0:
            self.logger.info("使用 sudo 运行 masscan（需要 root 权限）")
            cmd[0] = self.masscan_path  # 确保使用绝对路径
            cmd.insert(0, 'sudo')
        
        self.logger.info(f"执行命令: {' '.join(cmd)}\n")
        
        try:
            # 执行扫描
            start_time = time.time()
            
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1
            )
            
            # 实时输出扫描日志（节流）
            last_output_time = time.time()
            output_interval = 10  # 每 10 秒输出一次
            
            for line in process.stdout:
                line = line.strip()
                if line:
                    current_time = time.time()
                    if current_time - last_output_time >= output_interval:
                        self.logger.info(f"扫描中: {line}")
                        last_output_time = current_time
            
            process.wait()
            
            elapsed_time = time.time() - start_time
            
            if process.returncode != 0:
                self.logger.error(f"Masscan 执行失败，返回码: {process.returncode}")
                return None
            
            # 格式化耗时输出
            if elapsed_time >= 60:
                minutes = int(elapsed_time // 60)
                seconds = int(elapsed_time % 60)
                time_str = f"{minutes} 分 {seconds} 秒"
            else:
                time_str = f"{elapsed_time:.1f} 秒"
            
            print(f"\n{'='*70}")
            self.logger.info(f"✅ 扫描完成")
            self.logger.info(f"总耗时: {time_str} ({elapsed_time:.1f}s)")
            self.logger.info(f"扫描速率: {self.rate} packets/sec")
            print(f"{'='*70}\n")
            
            # 验证输出文件
            if not output_file.exists() or output_file.stat().st_size == 0:
                self.logger.warning(f"输出文件为空，可能没有发现开放端口")
                return output_file
            
            return output_file
            
        except KeyboardInterrupt:
            self.logger.warning("用户中断扫描")
            if process:
                process.terminate()
            return None
        except Exception as e:
            self.logger.error(f"扫描失败: {e}")
            return None
    
    def parse_scan_results(self, result_file: Path, asn: str) -> List[Dict]:
        """解析扫描结果
        
        Args:
            result_file: 扫描结果文件
            asn: ASN 号码
            
        Returns:
            解析后的结果列表
        """
        if not result_file.exists():
            self.logger.error(f"结果文件不存在: {result_file}")
            return []
        
        results = []
        
        try:
            with open(result_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    
                    # 跳过空行和注释
                    if not line or line.startswith('#'):
                        continue
                    
                    # 移除末尾的逗号（masscan JSON 格式问题）
                    if line.endswith(','):
                        line = line[:-1]
                    
                    try:
                        item = json.loads(line)
                        
                        # 提取信息
                        ip = item.get('ip')
                        ports_info = item.get('ports', [])
                        
                        for port_info in ports_info:
                            result = {
                                'asn': asn,
                                'ip': ip,
                                'port': port_info.get('port'),
                                'protocol': port_info.get('proto', 'tcp'),
                                'state': port_info.get('status', 'open'),
                                'timestamp': datetime.now().isoformat()
                            }
                            results.append(result)
                    
                    except json.JSONDecodeError as e:
                        continue
            
            self.logger.info(f"解析到 {len(results)} 条开放端口记录")
            return results
            
        except Exception as e:
            self.logger.error(f"解析结果失败: {e}")
            return []
    
    def save_results_to_file(self, results: List[Dict], output_file: Path):
        """保存结果到文件
        
        Args:
            results: 结果列表
            output_file: 输出文件路径
        """
        if not results:
            self.logger.info("没有结果需要保存")
            return
        
        # 确保目录存在
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            # 保存为 TXT 格式（ip:port 每行一个）
            with open(output_file, 'a') as f:
                for result in results:
                    f.write(f"{result['ip']}:{result['port']}\n")
            
            self.logger.info(f"✅ 结果已保存到: {output_file}")
            
        except Exception as e:
            self.logger.error(f"保存结果失败: {e}")


def main():
    """测试函数"""
    import json
    
    # 加载配置
    with open('config/config.json', 'r') as f:
        config = json.load(f)
    
    scanner = UbuntuMasscanScanner(config)
    
    # 测试扫描
    test_cidr_file = Path("cache/cidr/asn3758.txt")
    if test_cidr_file.exists():
        result_file = scanner.scan_cidr_file(test_cidr_file, "3758")
        if result_file:
            results = scanner.parse_scan_results(result_file, "3758")
            print(f"\n扫描结果: {len(results)} 条记录")


if __name__ == '__main__':
    main()
