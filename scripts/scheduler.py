#!/usr/bin/env python3
"""定时任务调度器 - 自动执行 ASN 扫描和验证任务"""

import os
import sys
import json
import time
import logging
import requests
import random
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict

import sys
import os
# 添加 scripts 目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from asn_queue_manager import ASNQueueManager
from cidr_fetcher import CIDRFetcher
from ubuntu_scanner import UbuntuMasscanScanner
from cidr_splitter import CIDRSplitter


class ProxyScheduler:
    """代理扫描调度器"""
    
    def __init__(self, config_file: str = 'config/config.json'):
        """初始化调度器
        
        Args:
            config_file: 配置文件路径
        """
        self.config = self._load_config(config_file)
        self.logger = self._setup_logger()
        
        # 初始化组件
        self.asn_manager = ASNQueueManager(
            self.config['asn']['list_file'],
            self.config['asn']['progress_file']
        )
        
        self.cidr_fetcher = CIDRFetcher(
            cache_dir=self.config['asn']['cidr_cache_dir'],
            api_url_template=self.config['asn']['cidr_api_url']
        )
        
        self.cidr_splitter = CIDRSplitter(
            max_ips_per_part=self.config['scanner']['max_ips_per_part'],
            split_large_cidr=self.config['asn']['split_large_cidr'],
            split_prefix=self.config['asn']['cidr_split_prefix']
        )
        
        self.scanner = UbuntuMasscanScanner(self.config)
        
        # 结果目录
        self.result_dir = Path(self.config['output']['result_dir'])
        self.scan_dir = self.result_dir / 'scan'
        self.validate_dir = self.result_dir / 'validate'
        
        self.result_dir.mkdir(parents=True, exist_ok=True)
        self.scan_dir.mkdir(parents=True, exist_ok=True)
        self.validate_dir.mkdir(parents=True, exist_ok=True)
        
        # 生成端口字符串（用于文件名）
        ports = self.config['scanner']['ports']
        if len(ports) == 1:
            self.ports_str = str(ports[0])
        else:
            self.ports_str = '-'.join(map(str, ports))
        
        # 随机延时配置
        scheduler_config = self.config.get('scheduler', {})
        self.random_delay_config = scheduler_config.get('random_delay', {
            'enabled': False,
            'between_scan_validate': {'min_seconds': 3, 'max_seconds': 5},
            'between_parts': {'min_seconds': 300, 'max_seconds': 480},
            'between_asns': {'min_seconds': 1200, 'max_seconds': 1800}
        })
        
        self.logger.info("调度器初始化完成")
    
    def _load_config(self, config_file: str) -> dict:
        """加载配置文件"""
        if not os.path.exists(config_file):
            raise FileNotFoundError(f"配置文件不存在: {config_file}")
        
        with open(config_file, 'r') as f:
            return json.load(f)
    
    def _setup_logger(self) -> logging.Logger:
        """设置日志"""
        log_dir = Path(self.config['output']['log_dir'])
        log_dir.mkdir(parents=True, exist_ok=True)
        
        log_file = log_dir / f"scheduler_{datetime.now().strftime('%Y%m%d')}.log"
        
        # 配置日志
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s,%(msecs)03d [%(levelname)s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler(sys.stdout)
            ]
        )
        
        return logging.getLogger(__name__)
    
    def random_sleep(self, delay_type: str, context: str = ""):
        """随机延时
        
        Args:
            delay_type: 延时类型 (between_scan_validate, between_parts, between_asns)
            context: 上下文信息（用于日志）
        """
        if not self.random_delay_config.get('enabled', False):
            return
        
        delay_config = self.random_delay_config.get(delay_type, {})
        min_sec = delay_config.get('min_seconds', 0)
        max_sec = delay_config.get('max_seconds', 0)
        
        if min_sec == 0 and max_sec == 0:
            return
        
        delay = random.randint(min_sec, max_sec)
        
        if delay >= 60:
            delay_str = f"{delay} 秒 ({delay//60} 分 {delay%60} 秒)"
        else:
            delay_str = f"{delay} 秒"
        
        if context:
            self.logger.info(f"{context} - 随机延时 {delay_str}")
        else:
            self.logger.info(f"随机延时 {delay_str}")
        
        time.sleep(delay)
    
    def validate_proxies(self, result_file: Path, asn: str) -> int:
        """验证代理
        
        Args:
            result_file: 扫描结果文件（ip:port 格式）
            asn: ASN 号码
            
        Returns:
            验证通过的代理数量
        """
        if not result_file.exists() or result_file.stat().st_size == 0:
            self.logger.info(f"ASN {asn} 没有待验证的代理")
            return 0
        
        # 读取代理列表
        with open(result_file, 'r') as f:
            proxies = [line.strip() for line in f if line.strip()]
        
        if not proxies:
            return 0
        
        self.logger.info(f"开始验证 ASN {asn} 的 {len(proxies)} 个代理...")
        
        # 获取验证配置
        validator_config = self.config['validator']
        check_url = validator_config['check_url']
        timeout = validator_config['timeout']
        workers = validator_config['workers']
        
        # 使用你现有的验证接口
        validated_count = 0
        validated_file = self.validate_dir / f"as{asn}_{self.ports_str}.txt"
        
        try:
            # 这里集成你的验证脚本逻辑
            # 由于你说有成熟的验证脚本和接口，这里提供一个框架
            
            from concurrent.futures import ThreadPoolExecutor, as_completed
            
            def verify_single_proxy(proxy: str) -> Optional[str]:
                """验证单个代理"""
                try:
                    # 调用你的验证接口
                    # 这里是示例，需要根据你的实际接口调整
                    proxies_dict = {
                        'http': f'socks5://{proxy}',
                        'https': f'socks5://{proxy}'
                    }
                    
                    response = requests.get(
                        f'{check_url}/headers',
                        proxies=proxies_dict,
                        timeout=timeout
                    )
                    
                    if response.status_code == 200:
                        return proxy
                    
                except:
                    pass
                
                return None
            
            # 并发验证
            with open(validated_file, 'w') as f:
                with ThreadPoolExecutor(max_workers=workers) as executor:
                    future_map = {executor.submit(verify_single_proxy, p): p for p in proxies}
                    
                    for future in as_completed(future_map):
                        try:
                            result = future.result()
                            if result:
                                f.write(f"{result}\n")
                                f.flush()
                                validated_count += 1
                                
                                # 每验证通过 10 个代理输出一次
                                if validated_count % 10 == 0:
                                    self.logger.info(f"已验证通过 {validated_count} 个代理...")
                        except:
                            pass
            
            self.logger.info(f"验证完成: {validated_count}/{len(proxies)} 个代理可用")
            
            if validated_count > 0:
                self.logger.info(f"验证结果已保存到: {validated_file}")
            else:
                # 没有结果，删除空文件
                if validated_file.exists():
                    validated_file.unlink()
                    self.logger.info(f"没有验证通过的代理，已删除空文件")
            
            return validated_count
            
        except Exception as e:
            self.logger.error(f"验证失败: {e}")
            return 0
    
    def run_single_part(self, asn: str, part_id: int, part_file: Path) -> bool:
        """执行单个 Part 的扫描任务
        
        Args:
            asn: ASN 号码
            part_id: Part 编号
            part_file: Part 文件路径
            
        Returns:
            是否成功
        """
        self.logger.info(f"\n{'='*70}")
        self.logger.info(f"开始扫描 ASN {asn} - Part {part_id}")
        self.logger.info(f"文件: {part_file.name}")
        self.logger.info(f"{'='*70}\n")
        
        try:
            # 1. 执行端口扫描
            self.logger.info(f"[1/3] 执行端口扫描...")
            scan_result_file = self.scanner.scan_cidr_file(part_file, f"{asn}_part{part_id}")
            
            if not scan_result_file:
                self.logger.error(f"扫描失败")
                self.asn_manager.mark_part_failed(asn, part_id, "扫描失败")
                return False
            
            # 2. 解析扫描结果
            self.logger.info(f"[2/3] 解析扫描结果...")
            results = self.scanner.parse_scan_results(scan_result_file, f"{asn}_part{part_id}")
            
            if not results:
                self.logger.info(f"Part {part_id} 没有发现开放端口")
                self.asn_manager.mark_part_completed(asn, part_id, 0)
                
                # 清理临时文件
                if scan_result_file.exists():
                    scan_result_file.unlink()
                
                return True
            
            # 保存扫描结果
            scan_output_file = self.scan_dir / f"as{asn}_part{part_id}_{self.ports_str}.txt"
            self.scanner.save_results_to_file(results, scan_output_file)
            
            # 扫描完成，随机延时 3-5 秒
            self.random_sleep('between_scan_validate', f"扫描发现 {len(results)} 个开放端口")
            
            # 3. 验证代理
            self.logger.info(f"[3/3] 验证代理...")
            validated_count = self.validate_proxies(scan_output_file, f"{asn}_part{part_id}")
            
            # 标记 Part 完成
            self.asn_manager.mark_part_completed(asn, part_id, validated_count)
            
            # 清理临时文件
            if scan_result_file.exists():
                scan_result_file.unlink()
            
            self.logger.info(f"Part {part_id} 完成: 扫描 {len(results)} 个端口，验证通过 {validated_count} 个代理")
            return True
            
        except KeyboardInterrupt:
            self.logger.warning(f"用户中断 Part {part_id}，下次将从此 Part 继续")
            # 不标记为失败，让下次继续执行
            raise
        except Exception as e:
            self.logger.error(f"处理 Part {part_id} 时发生异常: {e}", exc_info=True)
            self.asn_manager.mark_part_failed(asn, part_id, str(e))
            return False
    
    def run_single_task(self, asn: str) -> bool:
        """执行单个 ASN 的扫描任务（支持 Part 拆分）
        
        Args:
            asn: ASN 号码
            
        Returns:
            是否成功
        """
        self.logger.info(f"\n{'='*70}")
        self.logger.info(f"开始处理 ASN {asn}")
        self.logger.info(f"{'='*70}\n")
        
        try:
            # 1. 获取 CIDR 地址段
            self.logger.info(f"[步骤 1/5] 获取 CIDR 地址段...")
            cache_dir = Path(self.config['asn']['cidr_cache_dir'])
            cidr_file = cache_dir / f"asn{asn}.txt"
            
            # 如果 CIDR 文件不存在，获取
            if not cidr_file.exists():
                cidr_file = self.cidr_fetcher.fetch_and_cache(asn)
                
                if not cidr_file:
                    self.logger.error(f"无法获取 ASN {asn} 的 CIDR 地址段")
                    self.asn_manager.mark_failed(asn, "CIDR 获取失败")
                    return False
            
            # 验证 CIDR 文件
            if not self.cidr_fetcher.validate_cidr_file(cidr_file):
                self.logger.error(f"CIDR 文件无效: {cidr_file}")
                self.asn_manager.mark_failed(asn, "CIDR 文件无效")
                return False
            
            # 2. 检查进度文件中是否已有 Part 状态
            self.logger.info(f"[步骤 2/5] 检查任务进度...")
            status = self.asn_manager.get_asn_parts_status(asn)
            expected_total_parts = status.get('total_parts', 0)
            completed_parts = set(status.get('completed_parts', []))
            failed_parts = set(status.get('failed_parts', []))
            
            # 3. 拆分 CIDR（如果需要）
            self.logger.info(f"[步骤 3/5] 智能拆分 CIDR...")
            
            # 检查是否已有拆分的 Part 文件
            existing_parts = self.cidr_splitter.get_existing_parts(asn, cache_dir)
            
            if existing_parts:
                self.logger.info(f"发现已存在的 {len(existing_parts)} 个 Part 文件")
                part_files = existing_parts
            else:
                # 执行拆分
                self.logger.info(f"重新拆分 CIDR...")
                part_files = self.cidr_splitter.split_and_save(cidr_file, asn, cache_dir)
                
                if not part_files:
                    self.logger.error(f"CIDR 拆分失败")
                    self.asn_manager.mark_failed(asn, "CIDR 拆分失败")
                    return False
            
            # 验证 Part 数量是否一致（如果有进度记录）
            total_parts = len(part_files)
            if expected_total_parts > 0 and total_parts != expected_total_parts:
                self.logger.warning(f"⚠️  Part 数量不一致: 进度记录 {expected_total_parts} 个，实际 {total_parts} 个")
                self.logger.warning(f"可能是 CIDR 发生变化或缓存被删除，将使用实际的 Part 数量")
            
            # 初始化或更新 ASN Parts 状态
            if expected_total_parts == 0:
                # 第一次处理，初始化
                self.asn_manager.init_asn_parts(asn, total_parts)
            elif total_parts != expected_total_parts:
                # Part 数量变化，重新初始化（保留已完成的 Part，但可能不准确）
                self.logger.warning(f"重新初始化 Part 状态...")
                self.asn_manager.init_asn_parts(asn, total_parts)
            
            self.logger.info(f"[步骤 4/5] ASN {asn} 共 {total_parts} 个 Part")
            self.logger.info(f"已完成: {len(completed_parts)} 个，失败: {len(failed_parts)} 个，剩余: {total_parts - len(completed_parts)} 个")
            
            # 5. 循环扫描每个 Part
            self.logger.info(f"[步骤 5/5] 开始循环扫描 Part...")
            
            success_count = 0
            failed_count = 0
            
            for i, part_file in enumerate(part_files, 1):
                # 跳过已完成的 Part
                if i in completed_parts:
                    self.logger.info(f"跳过已完成的 Part {i}/{total_parts}")
                    success_count += 1
                    continue
                
                # 失败的 Part 会重试
                if i in failed_parts:
                    self.logger.info(f"重试之前失败的 Part {i}/{total_parts}")
                
                self.logger.info(f"\n处理 Part {i}/{total_parts}...")
                
                # 扫描 Part
                if self.run_single_part(asn, i, part_file):
                    success_count += 1
                    # 从失败列表中移除（如果存在）
                    if i in failed_parts:
                        self.asn_manager.remove_part_from_failed(asn, i)
                else:
                    failed_count += 1
                    self.logger.warning(f"Part {i} 失败")
                
                # Part 间随机延时 5-8 分钟
                if i < total_parts:
                    self.random_sleep('between_parts', f"Part {i} 完成")
            
            # 6. 检查是否全部完成
            self.logger.info(f"\n汇总结果...")
            self.logger.info(f"成功: {success_count}/{total_parts}, 失败: {failed_count}/{total_parts}")
            
            if self.asn_manager.is_asn_all_parts_completed(asn):
                self.logger.info(f"✅ ASN {asn} 所有 Part 已完成")
                self.asn_manager.mark_completed(asn, success_count)
                return True
            else:
                self.logger.warning(f"⚠️  ASN {asn} 部分 Part 失败")
                return False
            
        except KeyboardInterrupt:
            self.logger.warning(f"用户中断 ASN {asn}，下次将从未完成的 Part 继续")
            # 不标记为失败，保持 processing 状态
            raise
        except Exception as e:
            self.logger.error(f"处理 ASN {asn} 时发生异常: {e}", exc_info=True)
            self.asn_manager.mark_failed(asn, str(e))
            return False
    
    def run_once(self):
        """执行一次任务（处理一个 ASN）"""
        self.logger.info("="*70)
        self.logger.info("调度器启动 - 单次运行模式")
        self.logger.info("="*70)
        
        # 显示统计信息
        stats = self.asn_manager.get_statistics()
        self.logger.info(f"任务统计:")
        self.logger.info(f"  总计: {stats['total']} 个 ASN")
        self.logger.info(f"  已完成: {stats['completed']} ({stats['progress_percentage']}%)")
        self.logger.info(f"  失败: {stats['failed']}")
        self.logger.info(f"  跳过: {stats['skipped']}")
        self.logger.info(f"  剩余: {stats['remaining']}")
        
        # 获取下一个 ASN
        next_asn = self.asn_manager.get_next_asn()
        
        if not next_asn:
            self.logger.info("所有 ASN 已处理完成")
            return
        
        # 执行任务
        self.run_single_task(next_asn)
        
        self.logger.info("="*70)
        self.logger.info("单次任务完成")
        self.logger.info("="*70)
    
    def run_continuous(self, max_tasks: int = None):
        """连续运行模式（处理多个 ASN）
        
        Args:
            max_tasks: 最多处理的任务数，None 表示处理所有
        """
        self.logger.info("="*70)
        self.logger.info(f"调度器启动 - 连续运行模式")
        if max_tasks:
            self.logger.info(f"最多处理 {max_tasks} 个任务")
        self.logger.info("="*70)
        
        task_count = 0
        
        try:
            while True:
                # 获取下一个 ASN
                next_asn = self.asn_manager.get_next_asn()
                
                if not next_asn:
                    self.logger.info("所有 ASN 已处理完成")
                    break
                
                # 执行任务
                self.run_single_task(next_asn)
                
                task_count += 1
                
                # 检查是否达到最大任务数
                if max_tasks and task_count >= max_tasks:
                    self.logger.info(f"已达到最大任务数 {max_tasks}")
                    break
                
                # 任务间隔（避免请求过快）
                self.logger.info("等待 30 秒后继续下一个任务...")
                time.sleep(30)
        
        except KeyboardInterrupt:
            self.logger.warning("用户中断调度器")
        
        # 显示最终统计
        stats = self.asn_manager.get_statistics()
        self.logger.info("="*70)
        self.logger.info(f"调度器停止")
        self.logger.info(f"本次运行处理: {task_count} 个任务")
        self.logger.info(f"总进度: {stats['completed']}/{stats['total']} ({stats['progress_percentage']}%)")
        self.logger.info("="*70)


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='代理扫描调度器')
    parser.add_argument('--mode', choices=['once', 'continuous'], default='once',
                      help='运行模式: once=单次, continuous=连续')
    parser.add_argument('--max-tasks', type=int, default=None,
                      help='连续模式下最多处理的任务数')
    parser.add_argument('--config', default='config/config.json',
                      help='配置文件路径')
    parser.add_argument('-i', '--interactive', metavar='ASN',
                      help='交互模式: 指定单个 ASN 进行扫描（支持 209 或 as209 格式）')
    
    args = parser.parse_args()
    
    try:
        scheduler = ProxyScheduler(args.config)
        
        # 交互模式：扫描指定的 ASN
        if args.interactive:
            asn_input = args.interactive.strip()
            
            # 处理 as209 或 AS209 格式
            if asn_input.lower().startswith('as'):
                asn = asn_input[2:].strip()
            else:
                asn = asn_input
            
            # 验证 ASN 是否为数字
            if not asn.isdigit():
                print(f"错误: 无效的 ASN 格式: {args.interactive}")
                print("支持的格式: 209 或 as209")
                sys.exit(1)
            
            print(f"交互模式: 扫描 ASN {asn}")
            scheduler.run_single_task(asn)
        
        # 自动模式
        elif args.mode == 'once':
            scheduler.run_once()
        else:
            scheduler.run_continuous(args.max_tasks)
    
    except KeyboardInterrupt:
        print("\n用户中断程序")
        sys.exit(0)
    except Exception as e:
        print(f"调度器异常: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
