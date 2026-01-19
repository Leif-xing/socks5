#!/usr/bin/env python3
"""CIDR 智能拆分模块 - 将 CIDR 列表拆分为多个 Part 文件"""

import ipaddress
from pathlib import Path
from typing import List, Tuple, Dict
import json

from logger_config import get_logger


class CIDRSplitter:
    """CIDR 智能拆分器"""
    
    def __init__(self, max_ips_per_part: int = 200000, split_large_cidr: bool = True, split_prefix: int = 16):
        """初始化拆分器
        
        Args:
            max_ips_per_part: 每个 Part 文件的最大 IP 数量
            split_large_cidr: 是否拆分大 CIDR
            split_prefix: 拆分大 CIDR 时的目标前缀长度（如 16 表示 /16）
        """
        self.max_ips_per_part = max_ips_per_part
        self.split_large_cidr = split_large_cidr
        self.split_prefix = split_prefix
        self.logger = get_logger(__name__)
    
    def calculate_cidr_size(self, cidr: str) -> int:
        """计算 CIDR 的 IP 数量
        
        Args:
            cidr: CIDR 地址，如 "1.2.3.0/24"
            
        Returns:
            IP 数量
        """
        try:
            network = ipaddress.ip_network(cidr, strict=False)
            return network.num_addresses
        except ValueError as e:
            self.logger.error(f"无效的 CIDR: {cidr} - {e}")
            return 0
    
    def split_large_cidr_to_subnets(self, cidr: str) -> List[str]:
        """将大 CIDR 拆分为更小的子网
        
        Args:
            cidr: 大 CIDR 地址
            
        Returns:
            子网列表
        """
        try:
            network = ipaddress.ip_network(cidr, strict=False)
            
            # 如果已经小于等于目标前缀，不拆分
            if network.prefixlen >= self.split_prefix:
                return [cidr]
            
            # 拆分为目标前缀长度的子网
            subnets = list(network.subnets(new_prefix=self.split_prefix))
            subnet_strs = [str(subnet) for subnet in subnets]
            
            self.logger.info(f"拆分 {cidr} → {len(subnet_strs)} 个 /{self.split_prefix} 子网")
            return subnet_strs
            
        except Exception as e:
            self.logger.error(f"拆分 CIDR 失败 {cidr}: {e}")
            return [cidr]
    
    def read_cidr_list(self, cidr_file: Path) -> List[str]:
        """读取 CIDR 列表文件
        
        Args:
            cidr_file: CIDR 文件路径
            
        Returns:
            CIDR 列表
        """
        if not cidr_file.exists():
            self.logger.error(f"CIDR 文件不存在: {cidr_file}")
            return []
        
        with open(cidr_file, 'r') as f:
            cidrs = [line.strip() for line in f if line.strip()]
        
        return cidrs
    
    def split_cidr_list(self, cidr_list: List[str]) -> List[Tuple[List[str], int]]:
        """将 CIDR 列表智能拆分为多个 Part
        
        Args:
            cidr_list: CIDR 列表
            
        Returns:
            List of (part_cidrs, total_ips)，每个元素是一个 Part
        """
        parts = []
        current_part = []
        current_part_ips = 0
        
        total_cidrs = len(cidr_list)
        processed = 0
        
        for cidr in cidr_list:
            processed += 1
            
            # 计算 IP 数量
            cidr_size = self.calculate_cidr_size(cidr)
            
            if cidr_size == 0:
                continue
            
            # 如果单个 CIDR 超过阈值，需要拆分
            if cidr_size > self.max_ips_per_part and self.split_large_cidr:
                self.logger.info(f"大 CIDR 检测: {cidr} ({cidr_size:,} IP) - 进行拆分")
                
                # 如果当前 Part 有内容，先保存
                if current_part:
                    parts.append((current_part.copy(), current_part_ips))
                    current_part = []
                    current_part_ips = 0
                
                # 拆分大 CIDR
                subnets = self.split_large_cidr_to_subnets(cidr)
                
                # 将子网按阈值分组
                for subnet in subnets:
                    subnet_size = self.calculate_cidr_size(subnet)
                    
                    # 如果加入当前 Part 会超过阈值
                    if current_part_ips + subnet_size > self.max_ips_per_part:
                        if current_part:
                            parts.append((current_part.copy(), current_part_ips))
                        current_part = [subnet]
                        current_part_ips = subnet_size
                    else:
                        current_part.append(subnet)
                        current_part_ips += subnet_size
            
            else:
                # 小 CIDR，尝试累加到当前 Part
                if current_part_ips + cidr_size > self.max_ips_per_part:
                    # 当前 Part 已满，保存并创建新 Part
                    if current_part:
                        parts.append((current_part.copy(), current_part_ips))
                    current_part = [cidr]
                    current_part_ips = cidr_size
                else:
                    # 累加到当前 Part
                    current_part.append(cidr)
                    current_part_ips += cidr_size
            
            # 进度提示
            if processed % 10 == 0 or processed == total_cidrs:
                print(f"[PROGRESS] 处理 CIDR: {processed}/{total_cidrs}")
        
        # 保存最后一个 Part
        if current_part:
            parts.append((current_part, current_part_ips))
        
        return parts
    
    def save_parts_to_files(self, parts: List[Tuple[List[str], int]], asn: str, cache_dir: Path) -> List[Path]:
        """保存拆分后的 Part 文件
        
        Args:
            parts: Part 列表 [(cidrs, total_ips), ...]
            asn: ASN 号码
            cache_dir: 缓存目录
            
        Returns:
            Part 文件路径列表
        """
        cache_dir.mkdir(parents=True, exist_ok=True)
        part_files = []
        
        print(f"\n[INFO] 保存 {len(parts)} 个 Part 文件...")
        
        for i, (cidrs, total_ips) in enumerate(parts, 1):
            part_file = cache_dir / f"asn{asn}_part{i}.txt"
            
            with open(part_file, 'w') as f:
                for cidr in cidrs:
                    f.write(f"{cidr}\n")
            
            part_files.append(part_file)
            self.logger.info(f"Part {i}: {len(cidrs)} CIDR, {total_ips:,} IP → {part_file.name}")
        
        # 保存元数据
        metadata = {
            'asn': asn,
            'total_parts': len(parts),
            'parts': [
                {
                    'part_id': i,
                    'file': part_file.name,
                    'cidr_count': len(cidrs),
                    'ip_count': total_ips
                }
                for i, ((cidrs, total_ips), part_file) in enumerate(zip(parts, part_files), 1)
            ],
            'total_ips': sum(total_ips for _, total_ips in parts),
            'total_cidrs': sum(len(cidrs) for cidrs, _ in parts)
        }
        
        metadata_file = cache_dir / f"asn{asn}_parts_metadata.json"
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        self.logger.info(f"元数据已保存: {metadata_file.name}")
        
        return part_files
    
    def split_and_save(self, cidr_file: Path, asn: str, cache_dir: Path) -> List[Path]:
        """完整的拆分和保存流程
        
        Args:
            cidr_file: 原始 CIDR 文件
            asn: ASN 号码
            cache_dir: 缓存目录
            
        Returns:
            Part 文件路径列表
        """
        print(f"\n{'='*70}")
        print(f"开始拆分 ASN {asn} 的 CIDR 列表")
        print(f"配置: 每 Part 最多 {self.max_ips_per_part:,} IP")
        print(f"{'='*70}\n")
        
        # 读取 CIDR 列表
        cidr_list = self.read_cidr_list(cidr_file)
        
        if not cidr_list:
            self.logger.error("CIDR 列表为空")
            return []
        
        self.logger.info(f"读取到 {len(cidr_list)} 个 CIDR")
        
        # 计算总 IP 数量
        total_ips = sum(self.calculate_cidr_size(cidr) for cidr in cidr_list)
        self.logger.info(f"总 IP 数量: {total_ips:,}")
        
        # 拆分
        parts = self.split_cidr_list(cidr_list)
        
        print(f"\n[SUCCESS] 拆分完成: {len(parts)} 个 Part")
        
        # 保存到文件
        part_files = self.save_parts_to_files(parts, asn, cache_dir)
        
        print(f"\n{'='*70}")
        print(f"拆分总结:")
        print(f"  原始 CIDR 数量: {len(cidr_list)}")
        print(f"  总 IP 数量: {total_ips:,}")
        print(f"  拆分为: {len(parts)} 个 Part")
        print(f"  Part 文件: {[f.name for f in part_files]}")
        print(f"{'='*70}\n")
        
        return part_files
    
    def get_existing_parts(self, asn: str, cache_dir: Path) -> List[Path]:
        """获取已存在的 Part 文件
        
        Args:
            asn: ASN 号码
            cache_dir: 缓存目录
            
        Returns:
            Part 文件列表（按序号排序）
        """
        pattern = f"asn{asn}_part*.txt"
        part_files = sorted(cache_dir.glob(pattern))
        return part_files


def main():
    """测试函数"""
    import sys
    
    if len(sys.argv) < 2:
        print("用法: python3 cidr_splitter.py <ASN>")
        print("示例: python3 cidr_splitter.py 3758")
        sys.exit(1)
    
    asn = sys.argv[1]
    
    # 加载配置
    with open('config/config.json', 'r') as f:
        config = json.load(f)
    
    # 创建拆分器
    splitter = CIDRSplitter(
        max_ips_per_part=config['scanner']['max_ips_per_part'],
        split_large_cidr=config['asn']['split_large_cidr'],
        split_prefix=config['asn']['cidr_split_prefix']
    )
    
    # 拆分
    cidr_file = Path(config['asn']['cidr_cache_dir']) / f"asn{asn}.txt"
    cache_dir = Path(config['asn']['cidr_cache_dir'])
    
    if not cidr_file.exists():
        print(f"错误: CIDR 文件不存在: {cidr_file}")
        print("请先运行: python3 cidr_fetcher.py <ASN>")
        sys.exit(1)
    
    part_files = splitter.split_and_save(cidr_file, asn, cache_dir)
    
    print(f"\n✅ 完成！生成了 {len(part_files)} 个 Part 文件")


if __name__ == '__main__':
    main()
