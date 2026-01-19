#!/usr/bin/env python3
"""CIDR 地址段获取模块 - 从 ipinfo.io 或其他源获取 ASN 的 CIDR"""

import os
import re
import time
import requests
from pathlib import Path
from bs4 import BeautifulSoup
from typing import List, Optional

from logger_config import get_logger


class CIDRFetcher:
    """CIDR 地址段获取器"""
    
    def __init__(self, cache_dir: str = "cache/cidr", api_url_template: str = "https://ipinfo.io/AS{}"):
        """初始化 CIDR 获取器
        
        Args:
            cache_dir: CIDR 缓存目录
            api_url_template: API URL 模板，{asn} 会被替换为 ASN 号码
        """
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.api_url_template = api_url_template
        self.logger = get_logger(__name__)
        
        # User-Agent 列表，避免被封
        self.user_agents = [
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:109.0) Gecko/20100101 Firefox/121.0',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36'
        ]
    
    def get_cache_file(self, asn: str) -> Path:
        """获取缓存文件路径
        
        Args:
            asn: ASN 号码
            
        Returns:
            缓存文件路径
        """
        return self.cache_dir / f"asn{asn}.txt"
    
    def has_cache(self, asn: str) -> bool:
        """检查是否有缓存
        
        Args:
            asn: ASN 号码
            
        Returns:
            是否有缓存
        """
        cache_file = self.get_cache_file(asn)
        return cache_file.exists() and cache_file.stat().st_size > 0
    
    def read_cache(self, asn: str) -> List[str]:
        """读取缓存的 CIDR 列表
        
        Args:
            asn: ASN 号码
            
        Returns:
            CIDR 列表
        """
        cache_file = self.get_cache_file(asn)
        if not cache_file.exists():
            return []
        
        with open(cache_file, 'r') as f:
            return [line.strip() for line in f if line.strip()]
    
    def fetch_cidr_from_ipinfo(self, asn: str) -> List[str]:
        """从 ipinfo.io 获取 CIDR
        
        Args:
            asn: ASN 号码
            
        Returns:
            CIDR 列表
        """
        url = self.api_url_template.format(asn=asn)
        headers = {
            'User-Agent': self.user_agents[0]
        }
        
        try:
            self.logger.info(f"正在从 {url} 获取 CIDR...")
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            
            # 解析 HTML
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 使用正则表达式提取 CIDR 格式的地址
            cidr_pattern = re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}/\d{1,2}\b')
            page_text = soup.get_text()
            cidr_matches = cidr_pattern.findall(page_text)
            
            # 去重并排序
            cidr_list = sorted(set(cidr_matches))
            
            if not cidr_list:
                self.logger.warning(f"未从页面中提取到 CIDR 地址段")
                return []
            
            self.logger.info(f"获取到 {len(cidr_list)} 个 CIDR 地址段")
            return cidr_list
            
        except requests.RequestException as e:
            self.logger.error(f"请求失败: {e}")
            return []
        except Exception as e:
            self.logger.error(f"解析失败: {e}")
            return []
    
    def fetch_cidr_from_bgpview(self, asn: str) -> List[str]:
        """从 BGPView API 获取 CIDR（备用方案）
        
        Args:
            asn: ASN 号码
            
        Returns:
            CIDR 列表
        """
        url = f"https://api.bgpview.io/asn/{asn}/prefixes"
        
        try:
            self.logger.info(f"正在从 BGPView 获取 CIDR...")
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            # 提取 IPv4 前缀
            ipv4_prefixes = data.get('data', {}).get('ipv4_prefixes', [])
            cidr_list = [p['prefix'] for p in ipv4_prefixes]
            
            self.logger.info(f"获取到 {len(cidr_list)} 个 CIDR 地址段")
            return cidr_list
            
        except Exception as e:
            self.logger.error(f"BGPView 获取失败: {e}")
            return []
    
    def fetch_and_cache(self, asn: str, force_refresh: bool = False) -> Optional[Path]:
        """获取并缓存 CIDR
        
        Args:
            asn: ASN 号码
            force_refresh: 是否强制刷新缓存
            
        Returns:
            缓存文件路径，失败返回 None
        """
        cache_file = self.get_cache_file(asn)
        
        # 如果有缓存且不强制刷新，直接返回
        if not force_refresh and self.has_cache(asn):
            cidr_list = self.read_cache(asn)
            self.logger.info(f"使用缓存: {cache_file} ({len(cidr_list)} 个 CIDR)")
            return cache_file
        
        # 尝试从 ipinfo.io 获取
        cidr_list = self.fetch_cidr_from_ipinfo(asn)
        
        # 如果失败，尝试 BGPView
        if not cidr_list:
            self.logger.info("尝试备用数据源 BGPView...")
            time.sleep(2)  # 避免请求过快
            cidr_list = self.fetch_cidr_from_bgpview(asn)
        
        # 如果还是失败，返回 None
        if not cidr_list:
            self.logger.error(f"无法获取 ASN {asn} 的 CIDR 地址段")
            return None
        
        # 保存到缓存
        with open(cache_file, 'w') as f:
            for cidr in cidr_list:
                f.write(f"{cidr}\n")
        
        self.logger.info(f"已缓存到: {cache_file}")
        return cache_file
    
    def validate_cidr_file(self, cidr_file: Path) -> bool:
        """验证 CIDR 文件是否有效
        
        Args:
            cidr_file: CIDR 文件路径
            
        Returns:
            是否有效
        """
        if not cidr_file.exists():
            return False
        
        cidr_pattern = re.compile(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}/\d{1,2}$')
        
        try:
            with open(cidr_file, 'r') as f:
                lines = [line.strip() for line in f if line.strip()]
                
                if not lines:
                    return False
                
                # 至少检查前几行
                for line in lines[:5]:
                    if not cidr_pattern.match(line):
                        return False
                
                return True
        except:
            return False


def main():
    """测试函数"""
    import sys
    
    if len(sys.argv) < 2:
        print("用法: python3 cidr_fetcher.py <ASN>")
        print("示例: python3 cidr_fetcher.py 3758")
        sys.exit(1)
    
    asn = sys.argv[1]
    
    fetcher = CIDRFetcher()
    cache_file = fetcher.fetch_and_cache(asn)
    
    if cache_file:
        cidr_list = fetcher.read_cache(asn)
        print(f"\n获取到的 CIDR 地址段:")
        for cidr in cidr_list[:10]:  # 只显示前 10 个
            print(f"  {cidr}")
        if len(cidr_list) > 10:
            print(f"  ... 还有 {len(cidr_list) - 10} 个")


if __name__ == '__main__':
    main()
