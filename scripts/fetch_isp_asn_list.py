#!/usr/bin/env python3
"""
获取全球 ISP 类型的 ASN 列表
支持多个数据源：CAIDA、PeeringDB、RIPEStat
"""

import requests
import json
import time
from typing import List, Set
import re


class ISPASNFetcher:
    """ISP ASN 列表获取器"""
    
    def __init__(self, exclude_china: bool = False):
        self.asn_set: Set[int] = set()
        self.exclude_china = exclude_china
        self.china_asns = self._get_china_asn_ranges()
        
    def fetch_from_caida_as_rank(self) -> Set[int]:
        """
        从 CAIDA AS Rank 获取 ISP ASN
        这是最权威的 ASN 排名数据源
        """
        print("📡 正在从 CAIDA AS Rank 获取数据...")
        url = "https://api.asrank.caida.org/v2/restful/asns"
        
        asns = set()
        page = 0
        
        try:
            while True:
                params = {
                    'first': 1000,  # 每页 1000 条
                    'offset': page * 1000
                }
                
                response = requests.get(url, params=params, timeout=30)
                if response.status_code != 200:
                    break
                    
                data = response.json()
                asn_list = data.get('data', {}).get('asns', {}).get('edges', [])
                
                if not asn_list:
                    break
                
                for item in asn_list:
                    node = item.get('node', {})
                    asn = node.get('asn')
                    org_name = node.get('asnName', '')
                    
                    # 排除中国 ASN
                    if self._is_china_asn(asn, org_name):
                        continue
                    
                    # 过滤 ISP/Telecom/Internet Service Provider
                    if asn and self._is_isp_keyword(org_name):
                        asns.add(int(asn))
                
                print(f"  已获取 {len(asns)} 个 ISP ASN (页 {page + 1})...")
                page += 1
                time.sleep(1)  # 避免请求过快
                
                # 限制获取页数，避免过多
                if page >= 10:  # 最多获取 10000 条
                    break
                    
        except Exception as e:
            print(f"⚠️  CAIDA 数据获取出错: {e}")
        
        print(f"✅ CAIDA 共获取 {len(asns)} 个 ISP ASN")
        return asns
    
    def fetch_from_peeringdb(self) -> Set[int]:
        """
        从 PeeringDB 获取 ISP ASN
        PeeringDB 包含全球互联网交换点和运营商数据
        """
        print("📡 正在从 PeeringDB 获取数据...")
        url = "https://www.peeringdb.com/api/net"
        
        asns = set()
        
        try:
            params = {
                'skip': 0,
                'limit': 1000
            }
            
            while True:
                response = requests.get(url, params=params, timeout=30)
                if response.status_code != 200:
                    break
                
                data = response.json()
                networks = data.get('data', [])
                
                if not networks:
                    break
                
                for net in networks:
                    asn = net.get('asn')
                    net_type = net.get('info_type', '').lower()
                    name = net.get('name', '')
                    
                    # 排除中国 ASN
                    if self._is_china_asn(asn, name):
                        continue
                    
                    # 筛选 NSP (Network Service Provider) 或包含 ISP 关键词
                    if asn and (net_type == 'nsp' or self._is_isp_keyword(name)):
                        asns.add(int(asn))
                
                print(f"  已获取 {len(asns)} 个 ISP ASN...")
                params['skip'] += 1000
                time.sleep(1)
                
                # 限制请求次数
                if params['skip'] >= 10000:
                    break
                    
        except Exception as e:
            print(f"⚠️  PeeringDB 数据获取出错: {e}")
        
        print(f"✅ PeeringDB 共获取 {len(asns)} 个 ISP ASN")
        return asns
    
    def fetch_from_bgpview_top_isps(self) -> Set[int]:
        """
        从 BGPView 获取主流 ISP 的 ASN
        手动整理的全球主要 ISP 列表
        """
        print("📡 正在获取全球主流 ISP ASN...")
        
        # 全球主要 ISP ASN（手动整理的种子列表）
        major_isps = {
            # 美国
            7922: "Comcast Cable",
            20001: "Charter Communications",
            7018: "AT&T",
            3356: "Level 3 (Lumen)",
            701: "Verizon",
            6939: "Hurricane Electric",
            209: "CenturyLink",
            
            # 欧洲
            3320: "Deutsche Telekom",
            6830: "Liberty Global",
            5089: "Virgin Media (UK)",
            6805: "Telefonica",
            12322: "Proxad (Free)",
            3215: "Orange",
            
            # 亚洲（排除中国）
            7545: "TPG Telecom (澳大利亚)",
            2516: "KDDI (日本)",
            17676: "SoftBank (日本)",
            9583: "Bharti Airtel (印度)",
            
            # 拉美
            28573: "Claro Brasil",
            22047: "VTR Chile",
            6147: "Telefonica Peru",
            
            # 中东
            5384: "Emirates Telecom (UAE)",
            15802: "DU (UAE)",
        }
        
        # 如果启用排除中国，过滤掉中国 ASN
        if self.exclude_china:
            filtered_isps = {asn: name for asn, name in major_isps.items() 
                           if not self._is_china_asn(asn, name)}
            print(f"✅ 种子列表包含 {len(filtered_isps)} 个主流 ISP ASN（已排除中国）")
            return set(filtered_isps.keys())
        
        print(f"✅ 种子列表包含 {len(major_isps)} 个主流 ISP ASN")
        return set(major_isps.keys())
    
    def fetch_large_asns_from_bgpview(self, min_prefixes: int = 100) -> Set[int]:
        """
        从 BGPView 获取拥有大量 IP 段的 ASN（通常是 ISP）
        参数 min_prefixes: 最少前缀数量
        """
        print(f"📡 正在从 BGPView 获取大型 ASN (>= {min_prefixes} 前缀)...")
        
        asns = set()
        
        # BGPView 没有直接的批量 API，这里使用启发式方法
        # 扫描常见 ASN 范围
        ranges = [
            (1, 10000),      # 早期分配的 ASN，多为大型运营商
            (10000, 30000),  # 主要运营商范围
        ]
        
        for start, end in ranges:
            print(f"  扫描 ASN 范围 {start}-{end}...")
            for asn in range(start, min(end, start + 100)):  # 限制扫描数量
                try:
                    url = f"https://api.bgpview.io/asn/{asn}"
                    response = requests.get(url, timeout=10)
                    
                    if response.status_code == 200:
                        data = response.json()
                        asn_data = data.get('data', {})
                        
                        ipv4_count = asn_data.get('ipv4_prefix_count', 0)
                        name = asn_data.get('name', '')
                        
                        # 排除中国 ASN
                        if self._is_china_asn(asn, name):
                            continue
                        
                        if ipv4_count >= min_prefixes or self._is_isp_keyword(name):
                            asns.add(int(asn))
                            print(f"    ✓ AS{asn}: {name} ({ipv4_count} prefixes)")
                    
                    time.sleep(0.5)  # BGPView 有速率限制
                    
                except Exception as e:
                    continue
        
        print(f"✅ BGPView 扫描获取 {len(asns)} 个大型 ASN")
        return asns
    
    def _get_china_asn_ranges(self) -> Set[int]:
        """
        获取中国大陆的 ASN 列表
        包括主要运营商和已知的中国 ASN 范围
        """
        china_asns = set()
        
        # 中国主要运营商 ASN
        major_china_asns = {
            # 中国电信
            4134, 4809, 23724, 133774, 133775, 134419, 134420, 134543, 134744, 134755,
            134756, 134760, 134761, 134762, 134764, 134765, 134766, 134768, 134769, 134770,
            134771, 134772, 134773, 134774, 134775, 134776, 134810, 136958, 137686, 137687,
            137688, 137689, 137690, 137691, 137692, 137693, 138029, 138182, 138370, 138371,
            138387, 138513, 138514, 138538, 138545, 138679, 138950, 139018, 139019, 139023,
            139057, 139061, 139080, 139108, 139126, 139127, 139128, 139155, 139172, 139177,
            139178, 139179, 139180, 139183, 139188, 139189, 139201, 139203, 139216, 139220,
            
            # 中国联通
            4837, 9929, 17623, 136574, 136591, 136600, 136958, 137688, 137689, 137690,
            138421, 138513, 140057, 140083, 140290, 140291, 140292, 140293, 140294, 140295,
            140296, 140297, 140298, 140299, 140300, 140330, 140331, 140334, 140335, 140336,
            140345, 140346, 140364, 140365, 140368, 140369, 140370, 140371, 140530, 140533,
            140543, 140553, 140726, 140731, 140735, 140936, 140988, 141157, 141425, 141739,
            
            # 中国移动
            9808, 24400, 24445, 56040, 56041, 56042, 56044, 56046, 56047, 132019, 132147,
            132203, 132225, 132353, 134098, 134417, 134418, 134419, 134420, 134478, 134488,
            134542, 134543, 134549, 134577, 134578, 134579, 134755, 134756, 134762, 134763,
            134764, 134765, 134766, 134768, 134769, 134770, 134771, 134772, 134773, 134774,
            134775, 134810, 139007, 139057, 139061, 139080, 139118, 139138, 139172, 139177,
            139178, 139179, 139180, 139183, 139188, 139189, 139201, 139203, 139216, 139220,
            
            # 中国教育网
            4538, 23910, 24349, 24350, 24351, 24352, 24353, 24354, 24355, 24356, 24357,
            24358, 24359, 24360, 24361, 24362, 24363, 24364, 24365, 24366, 24367, 55539,
            
            # 其他中国 ASN
            4847, 7497, 7653, 9394, 9800, 9801, 9802, 9803, 9804, 9805, 9806, 9807,
            17638, 17799, 17816, 17897, 18118, 23650, 23724, 24137, 24139, 24371, 24400,
            24406, 24407, 24408, 24409, 24410, 24411, 24412, 24413, 24414, 24415, 24416,
            37963, 38019, 38057, 38283, 45062, 45071, 45077, 45090, 45357, 55467, 55468,
            55990, 55994, 56000, 56001, 56002, 56003, 56004, 56005, 56006, 56007, 56008,
            56011, 56012, 56013, 56014, 56015, 56016, 56017, 56018, 56019, 56020, 56021,
            56022, 56023, 56024, 56025, 56026, 56027, 56028, 56029, 56030, 56031, 56032,
            56033, 56034, 56035, 56036, 56037, 56038, 56039, 56040, 56041, 56042, 56043,
            56044, 56045, 56046, 56047, 56048, 58453, 58461, 58466, 58517, 58519, 58536,
            58540, 58541, 58542, 58543, 58563, 58571, 58579, 58593, 58763, 58772, 58834,
            58850, 58852, 58854, 58863, 58866, 58879, 59019, 59022, 59029, 59034, 59037,
            59045, 59050, 59053, 59056, 59065, 131285, 131325, 131326, 131477, 131482,
            131506, 131555, 132019, 132147, 132153, 132203, 132225, 132352, 132353, 132510,
            132525, 132553, 133118, 133194, 133219, 133465, 133465, 133512, 133513, 133515,
            133517, 133518, 133555, 133774, 133775, 133776, 133843, 133865, 134098,
        }
        
        china_asns.update(major_china_asns)
        
        # 中国 ASN 常见范围（启发式规则）
        # 根据 APNIC 分配规则，这些范围通常分配给中国
        china_ranges = [
            (131072, 132095),  # 早期中国分配
            (132352, 135999),  # 中国主要范围
            (136192, 141823),  # 中国扩展范围
        ]
        
        for start, end in china_ranges:
            china_asns.update(range(start, end + 1))
        
        return china_asns
    
    def _is_china_asn(self, asn: int, name: str = "") -> bool:
        """
        判断是否为中国大陆 ASN
        结合 ASN 号段和名称关键词判断
        """
        if not self.exclude_china:
            return False
        
        # 确保 ASN 是整数类型
        if asn is None:
            return False
        
        try:
            asn = int(asn)
        except (ValueError, TypeError):
            return False
        
        # 检查 ASN 是否在中国范围内
        if asn in self.china_asns:
            return True
        
        # 检查名称中是否包含中国相关关键词
        china_keywords = [
            'china', 'chinese', 'cn', 'chinanet', 'cernet',
            '中国', '电信', '联通', '移动', '教育网', '长城', '中华',
            'beijing', 'shanghai', 'guangzhou', 'shenzhen',
            'ctc', 'cnc', 'cmc', 'cucc', 'cmcc', 'chinamobile',
            'chinaunicom', 'chinatelecom'
        ]
        
        name_lower = name.lower()
        return any(keyword in name_lower for keyword in china_keywords)
    
    def _is_isp_keyword(self, text: str) -> bool:
        """判断是否包含 ISP 相关关键词"""
        isp_keywords = [
            'isp', 'telecom', 'telecommunications', 'internet service',
            'broadband', 'cable', 'fiber', 'network provider', 'communications',
            'telco', 'mobile', 'wireless', 'provider', 'carrier',
            '电信', '联通', '移动', '网络', '宽带'
        ]
        
        text_lower = text.lower()
        return any(keyword in text_lower for keyword in isp_keywords)
    
    def fetch_all(self, sources: List[str] = None) -> Set[int]:
        """
        从所有数据源获取 ISP ASN
        sources: 数据源列表，可选 ['caida', 'peeringdb', 'bgpview', 'major']
        """
        if sources is None:
            sources = ['major', 'caida']  # 默认只使用快速数据源
        
        print("🚀 开始获取全球 ISP ASN 列表...\n")
        
        all_asns = set()
        
        if 'major' in sources:
            all_asns.update(self.fetch_from_bgpview_top_isps())
        
        if 'caida' in sources:
            all_asns.update(self.fetch_from_caida_as_rank())
        
        if 'peeringdb' in sources:
            all_asns.update(self.fetch_from_peeringdb())
        
        if 'bgpview' in sources:
            all_asns.update(self.fetch_large_asns_from_bgpview())
        
        self.asn_set = all_asns
        return all_asns
    
    def save_to_file(self, filename: str = "config/isp_asn_list.txt"):
        """保存 ASN 列表到文件"""
        sorted_asns = sorted(self.asn_set)
        
        with open(filename, 'w') as f:
            for asn in sorted_asns:
                f.write(f"{asn}\n")
        
        print(f"\n💾 已保存 {len(sorted_asns)} 个 ASN 到 {filename}")
        
    def save_with_metadata(self, filename: str = "config/isp_asn_list.json"):
        """保存带元数据的 ASN 列表"""
        asn_data = {
            'total': len(self.asn_set),
            'generated_at': time.strftime('%Y-%m-%d %H:%M:%S'),
            'asns': sorted(list(self.asn_set))
        }
        
        with open(filename, 'w') as f:
            json.dump(asn_data, f, indent=2)
        
        print(f"💾 已保存元数据到 {filename}")


def main():
    """主函数"""
    # 默认排除中国大陆 ASN
    exclude_china = True
    
    print("🌍 全球 ISP ASN 列表获取工具")
    print(f"{'='*60}")
    print(f"⚠️  已配置：排除中国大陆 ASN")
    print(f"{'='*60}\n")
    
    fetcher = ISPASNFetcher(exclude_china=exclude_china)
    
    # 选择数据源
    # 'major': 快速，主流 ISP（推荐）
    # 'caida': 较慢，权威数据，需要网络访问
    # 'peeringdb': 较慢，全球运营商数据
    # 'bgpview': 很慢，逐个扫描
    
    print("请选择数据源：")
    print("1. 仅主流 ISP（快速，约 20 个）")
    print("2. 主流 ISP + CAIDA（推荐，约 1000-5000 个）✨")
    print("3. 所有数据源（慢，可能超过 10000 个）")
    
    choice = input("请输入选项 (1/2/3) [默认 2]: ").strip() or "2"
    
    if choice == "1":
        sources = ['major']
    elif choice == "2":
        sources = ['major', 'caida']
    else:
        sources = ['major', 'caida', 'peeringdb']
    
    # 获取数据
    asns = fetcher.fetch_all(sources=sources)
    
    print(f"\n{'='*60}")
    print(f"✅ 总共获取 {len(asns)} 个 ISP ASN")
    print(f"{'='*60}\n")
    
    # 保存文件
    fetcher.save_to_file("config/isp_asn_list.txt")
    fetcher.save_with_metadata("config/isp_asn_list.json")
    
    print("\n✨ 完成！")


if __name__ == "__main__":
    main()
