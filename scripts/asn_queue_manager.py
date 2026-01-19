#!/usr/bin/env python3
"""ASN 任务队列管理器 - 管理 ASN 扫描进度和队列"""

import json
import os
from datetime import datetime
from typing import Optional, Dict, List
from pathlib import Path

from logger_config import get_logger


class ASNQueueManager:
    """ASN 任务队列管理器 - 支持 ASN + Part 级别的进度追踪"""
    
    def __init__(self, asn_list_file: str, progress_file: str):
        """初始化队列管理器
        
        Args:
            asn_list_file: ASN 列表文件路径
            progress_file: 进度文件路径
        """
        self.asn_list_file = Path(asn_list_file)
        self.progress_file = Path(progress_file)
        self.asn_list = []
        self.progress = {}
        self.logger = get_logger(__name__)
        
        self._load_asn_list()
        self._load_progress()
    
    def _load_asn_list(self):
        """加载 ASN 列表"""
        if not self.asn_list_file.exists():
            raise FileNotFoundError(f"ASN 列表文件不存在: {self.asn_list_file}")
        
        with open(self.asn_list_file, 'r') as f:
            self.asn_list = [line.strip() for line in f if line.strip().isdigit()]
        
        self.logger.info(f"加载 {len(self.asn_list)} 个 ASN")
    
    def _load_progress(self):
        """加载进度文件"""
        if self.progress_file.exists():
            with open(self.progress_file, 'r') as f:
                self.progress = json.load(f)
            
            # 兼容旧版本格式
            if 'completed_parts' not in self.progress:
                self.progress['completed_parts'] = []
            if 'asn_parts_status' not in self.progress:
                self.progress['asn_parts_status'] = {}
            
            completed_count = len(self.progress.get('completed', []))
            parts_count = len(self.progress.get('completed_parts', []))
            self.logger.info(f"加载进度: {completed_count} 个 ASN 完成, {parts_count} 个 Part 完成")
        else:
            self.progress = {
                'current_index': 0,
                'completed': [],
                'completed_parts': [],  # 已完成的 Part (格式: "asn_partN")
                'failed': [],
                'skipped': [],
                'asn_parts_status': {},  # ASN 的 Part 状态追踪
                'last_update': None
            }
            self._save_progress()
    
    def _save_progress(self):
        """保存进度文件"""
        self.progress['last_update'] = datetime.now().isoformat()
        
        # 确保目录存在
        self.progress_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(self.progress_file, 'w') as f:
            json.dump(self.progress, f, indent=2, ensure_ascii=False)
    
    def get_next_asn(self) -> Optional[str]:
        """获取下一个待扫描的 ASN
        
        Returns:
            ASN 号码，如果没有则返回 None
        """
        current_index = self.progress.get('current_index', 0)
        completed = set(self.progress.get('completed', []))
        failed = set(self.progress.get('failed', []))
        skipped = set(self.progress.get('skipped', []))
        
        # 从当前索引开始查找未处理的 ASN
        for i in range(current_index, len(self.asn_list)):
            asn = self.asn_list[i]
            if asn not in completed and asn not in failed and asn not in skipped:
                self.progress['current_index'] = i
                self._save_progress()
                return asn
        
        # 如果没有找到，返回 None
        self.logger.info("所有 ASN 已处理完成")
        return None
    
    def get_asn_parts_status(self, asn: str) -> Dict:
        """获取 ASN 的 Part 状态
        
        Args:
            asn: ASN 号码
            
        Returns:
            Part 状态字典
        """
        return self.progress.get('asn_parts_status', {}).get(asn, {
            'total_parts': 0,
            'completed_parts': [],
            'failed_parts': []
        })
    
    def init_asn_parts(self, asn: str, total_parts: int):
        """初始化 ASN 的 Part 信息
        
        Args:
            asn: ASN 号码
            total_parts: 总 Part 数量
        """
        if 'asn_parts_status' not in self.progress:
            self.progress['asn_parts_status'] = {}
        
        self.progress['asn_parts_status'][asn] = {
            'total_parts': total_parts,
            'completed_parts': [],
            'failed_parts': []
        }
        self._save_progress()
        self.logger.info(f"初始化 ASN {asn}: {total_parts} 个 Part")
    
    def mark_part_completed(self, asn: str, part_id: int, result_count: int = 0):
        """标记某个 Part 为已完成
        
        Args:
            asn: ASN 号码
            part_id: Part 编号
            result_count: 结果数量
        """
        part_key = f"{asn}_part{part_id}"
        
        if 'completed_parts' not in self.progress:
            self.progress['completed_parts'] = []
        
        if part_key not in self.progress['completed_parts']:
            self.progress['completed_parts'].append(part_key)
        
        # 更新 ASN 的 Part 状态
        if 'asn_parts_status' not in self.progress:
            self.progress['asn_parts_status'] = {}
        
        if asn not in self.progress['asn_parts_status']:
            self.progress['asn_parts_status'][asn] = {
                'total_parts': 0,
                'completed_parts': [],
                'failed_parts': []
            }
        
        if part_id not in self.progress['asn_parts_status'][asn]['completed_parts']:
            self.progress['asn_parts_status'][asn]['completed_parts'].append(part_id)
        
        self._save_progress()
        self.logger.info(f"Part {part_key} 已标记为完成 (结果数: {result_count})")
    
    def mark_part_failed(self, asn: str, part_id: int, error: str = ""):
        """标记某个 Part 为失败
        
        Args:
            asn: ASN 号码
            part_id: Part 编号
            error: 错误信息
        """
        if 'asn_parts_status' not in self.progress:
            self.progress['asn_parts_status'] = {}
        
        if asn not in self.progress['asn_parts_status']:
            self.progress['asn_parts_status'][asn] = {
                'total_parts': 0,
                'completed_parts': [],
                'failed_parts': []
            }
        
        if part_id not in self.progress['asn_parts_status'][asn]['failed_parts']:
            self.progress['asn_parts_status'][asn]['failed_parts'].append(part_id)
        
        self._save_progress()
        self.logger.warning(f"Part {asn}_part{part_id} 标记为失败: {error}")
    
    def remove_part_from_failed(self, asn: str, part_id: int):
        """从失败列表中移除 Part（重试成功后调用）
        
        Args:
            asn: ASN 号码
            part_id: Part 编号
        """
        if 'asn_parts_status' in self.progress and asn in self.progress['asn_parts_status']:
            failed_parts = self.progress['asn_parts_status'][asn].get('failed_parts', [])
            if part_id in failed_parts:
                failed_parts.remove(part_id)
                self._save_progress()
                self.logger.info(f"Part {asn}_part{part_id} 重试成功，已从失败列表移除")
    
    def is_asn_all_parts_completed(self, asn: str) -> bool:
        """检查 ASN 的所有 Part 是否都已完成
        
        Args:
            asn: ASN 号码
            
        Returns:
            是否全部完成
        """
        status = self.get_asn_parts_status(asn)
        total = status.get('total_parts', 0)
        completed = len(status.get('completed_parts', []))
        
        if total == 0:
            return False
        
        return completed >= total
    
    def mark_completed(self, asn: str, result_count: int = 0):
        """标记 ASN 为已完成
        
        Args:
            asn: ASN 号码
            result_count: 扫描到的结果数量
        """
        if 'completed' not in self.progress:
            self.progress['completed'] = []
        
        if 'completed_details' not in self.progress:
            self.progress['completed_details'] = {}
        
        if asn not in self.progress['completed']:
            self.progress['completed'].append(asn)
        
        self.progress['completed_details'][asn] = {
            'timestamp': datetime.now().isoformat(),
            'result_count': result_count
        }
        
        # 更新索引
        if asn in self.asn_list:
            index = self.asn_list.index(asn)
            if index >= self.progress.get('current_index', 0):
                self.progress['current_index'] = index + 1
        
        self._save_progress()
        self.logger.info(f"ASN {asn} 已标记为完成 (结果数: {result_count})")
    
    def mark_failed(self, asn: str, error: str = ""):
        """标记 ASN 为失败
        
        Args:
            asn: ASN 号码
            error: 错误信息
        """
        if 'failed' not in self.progress:
            self.progress['failed'] = []
        
        if 'failed_details' not in self.progress:
            self.progress['failed_details'] = {}
        
        if asn not in self.progress['failed']:
            self.progress['failed'].append(asn)
        
        self.progress['failed_details'][asn] = {
            'timestamp': datetime.now().isoformat(),
            'error': error
        }
        
        self._save_progress()
        self.logger.warning(f"ASN {asn} 标记为失败: {error}")
    
    def mark_skipped(self, asn: str, reason: str = ""):
        """标记 ASN 为跳过
        
        Args:
            asn: ASN 号码
            reason: 跳过原因
        """
        if 'skipped' not in self.progress:
            self.progress['skipped'] = []
        
        if 'skipped_details' not in self.progress:
            self.progress['skipped_details'] = {}
        
        if asn not in self.progress['skipped']:
            self.progress['skipped'].append(asn)
        
        self.progress['skipped_details'][asn] = {
            'timestamp': datetime.now().isoformat(),
            'reason': reason
        }
        
        self._save_progress()
        self.logger.info(f"ASN {asn} 已跳过: {reason}")
    
    def get_statistics(self) -> Dict:
        """获取统计信息
        
        Returns:
            统计信息字典
        """
        total = len(self.asn_list)
        completed = len(self.progress.get('completed', []))
        failed = len(self.progress.get('failed', []))
        skipped = len(self.progress.get('skipped', []))
        remaining = total - completed - failed - skipped
        
        return {
            'total': total,
            'completed': completed,
            'failed': failed,
            'skipped': skipped,
            'remaining': remaining,
            'progress_percentage': round((completed / total * 100), 2) if total > 0 else 0,
            'last_update': self.progress.get('last_update')
        }
    
    def reset_progress(self):
        """重置进度（慎用）"""
        self.progress = {
            'current_index': 0,
            'completed': [],
            'failed': [],
            'skipped': [],
            'last_update': None
        }
        self._save_progress()
        self.logger.warning("进度已重置")
    
    def reset_failed(self):
        """重置失败的 ASN，允许重新尝试"""
        if 'failed' in self.progress:
            failed_count = len(self.progress['failed'])
            self.progress['failed'] = []
            if 'failed_details' in self.progress:
                self.progress['failed_details'] = {}
            self._save_progress()
            self.logger.info(f"已重置 {failed_count} 个失败的 ASN")


def main():
    """测试函数"""
    manager = ASNQueueManager('config/isp_asn_list.txt', 'config/asn_progress.json')
    
    print("\n统计信息:")
    stats = manager.get_statistics()
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    print("\n获取下一个 ASN:")
    next_asn = manager.get_next_asn()
    if next_asn:
        print(f"  下一个 ASN: {next_asn}")


if __name__ == '__main__':
    main()
