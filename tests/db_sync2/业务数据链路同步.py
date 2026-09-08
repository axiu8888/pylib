"""
描述:
   业务数据链路同步脚本 - 将指定组及其关联的阶段、配方周期、配方数据从源数据库同步到目标数据库
   同步内容:
     1. hs_groups - 组表
     2. hs_groups_stage - 组阶段关联表
     3. hs_stage - 阶段表
     4. hs_recipel_cycle - 配方周期表
     5. hs_recipel - 配方表
   同步策略: 如果目标数据库已存在则跳过
创建人:
"""

import psycopg2
import psycopg2.extras
from datetime import datetime


class BusinessDataSyncTool:
    def __init__(self, source_config, target_config, sync_strategy='skip'):
        """
        初始化同步工具
        
        参数:
            source_config: 源数据库配置字典 {host, port, dbname, user, password}
            target_config: 目标数据库配置字典 {host, port, dbname, user, password}
            sync_strategy: 同步策略 'skip'-跳过已存在, 'update'-更新已存在
        """
        self.source_config = source_config
        self.target_config = target_config
        self.sync_strategy = sync_strategy
        self.source_conn = None
        self.target_conn = None
    
    def connect_databases(self):
        """连接源数据库和目标数据库"""
        try:
            print(f"正在连接源数据库: {self.source_config['host']}:{self.source_config['port']}/{self.source_config['dbname']}")
            self.source_conn = psycopg2.connect(**self.source_config)
            self.source_conn.autocommit = False
            print("✓ 源数据库连接成功")
            
            print(f"正在连接目标数据库: {self.target_config['host']}:{self.target_config['port']}/{self.target_config['dbname']}")
            self.target_conn = psycopg2.connect(**self.target_config)
            self.target_conn.autocommit = False
            print("✓ 目标数据库连接成功")
            
        except Exception as e:
            print(f"✗ 数据库连接失败: {e}")
            raise
    
    def close_connections(self):
        """关闭数据库连接"""
        if self.source_conn:
            self.source_conn.close()
        if self.target_conn:
            self.target_conn.close()
        print("数据库连接已关闭")
    
    def get_source_cursor(self):
        """获取源数据库游标"""
        return self.source_conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    
    def get_target_cursor(self):
        """获取目标数据库游标"""
        return self.target_conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    
    def sync_business_by_group_id(self, group_id):
        """
        根据组ID同步业务数据链路
        
        参数:
            group_id: 组ID
        """
        strategy_text = "跳过已存在" if self.sync_strategy == 'skip' else "更新已存在"
        print("=" * 60)
        print("PostgreSQL 业务数据链路同步工具")
        print("=" * 60)
        print(f"源数据库: {self.source_config['host']}:{self.source_config['port']}/{self.source_config['dbname']}")
        print(f"目标数据库: {self.target_config['host']}:{self.target_config['port']}/{self.target_config['dbname']}")
        print(f"组ID: {group_id}")
        print(f"同步策略: {strategy_text}")
        print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 60)
        
        try:
            # 连接数据库
            self.connect_databases()
            
            # 查找组
            group_data = self._find_group(group_id)
            
            if not group_data:
                print(f"\n✗ 未找到ID为 '{group_id}' 的组")
                return False
            
            print(f"\n✓ 找到组: ID={group_data['id']}, 名称={group_data.get('name', 'N/A')}")
            
            # 同步组
            group_synced = self._sync_group(group_data)
            
            # if group_synced:
                # 同步组阶段关联
            stage_link_count = self._sync_groups_stage(group_data['id'])
            print(f"\n✓ 组阶段关联同步完成，共同步 {stage_link_count} 条记录")

            # 同步阶段（通过组阶段关联获取）
            stage_count = self._sync_stages_by_group(group_data['id'])
            print(f"✓ 阶段同步完成，共同步 {stage_count} 条记录")

            # 同步配方周期（通过阶段获取）
            cycle_count = self._sync_recipel_cycles_by_group(group_data['id'])
            print(f"✓ 配方周期同步完成，共同步 {cycle_count} 条记录")

            # 同步配方（通过配方周期获取）
            recipel_count = self._sync_recipels_by_group(group_data['id'])
            print(f"✓ 配方同步完成，共同步 {recipel_count} 条记录")
            # else:
            #     print(f"\n⚠ 组已存在，跳过关联数据同步")
            
            print("\n" + "=" * 60)
            print("✓ 业务数据同步完成!")
            print(f"结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print("=" * 60)
            
            return True
            
        except Exception as e:
            print("\n" + "=" * 60)
            print(f"✗ 同步过程中出现错误: {e}")
            import traceback
            traceback.print_exc()
            print("=" * 60)
            raise
        finally:
            self.close_connections()
    
    def _find_group(self, group_id):
        """
        根据ID查找组
        
        参数:
            group_id: 组ID
        
        返回:
            组数据字典，未找到返回None
        """
        cursor_src = self.get_source_cursor()
        
        try:
            cursor_src.execute("SELECT * FROM hs_groups WHERE id = %s", (group_id,))
            group = cursor_src.fetchone()
            
            if group:
                return dict(group)
            return None
            
        except Exception as e:
            print(f"✗ 查找组失败: {e}")
            raise
        finally:
            cursor_src.close()
    
    def _sync_group(self, group_data):
        """
        同步组到目标数据库
        
        参数:
            group_data: 组数据字典
        
        返回:
            True-新插入或更新, False-已存在跳过
        """
        cursor_tgt = self.get_target_cursor()
        
        try:
            # 检查组是否已存在
            cursor_tgt.execute("SELECT id FROM hs_groups WHERE id = %s", (group_data['id'],))
            exists = cursor_tgt.fetchone()
            
            if exists:
                if self.sync_strategy == 'skip':
                    print(f"\n⚠ 组(ID={group_data['id']})已存在于目标数据库，跳过")
                    return False
                else:
                    # 更新已有记录
                    self._update_record(cursor_tgt, 'hs_groups', group_data)
                    print(f"\n✓ 组更新成功: ID={group_data['id']}")
                    return True
            
            # 获取hs_groups表的所有列名
            cursor_tgt.execute("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'hs_groups' 
                ORDER BY ordinal_position
            """)
            columns = [row['column_name'] for row in cursor_tgt.fetchall()]
            
            # 构建INSERT语句
            filtered_columns = [col for col in columns if col in group_data]
            columns_str = ', '.join(filtered_columns)
            placeholders = ', '.join(['%s'] * len(filtered_columns))
            values = [group_data[col] for col in filtered_columns]
            
            sql = f"INSERT INTO hs_groups ({columns_str}) VALUES ({placeholders})"
            cursor_tgt.execute(sql, values)
            self.target_conn.commit()
            
            print(f"\n✓ 组同步成功: ID={group_data['id']}")
            return True
            
        except Exception as e:
            self.target_conn.rollback()
            print(f"✗ 组同步失败: {e}")
            raise
        finally:
            cursor_tgt.close()
    
    def _sync_groups_stage(self, group_id):
        """
        同步组阶段关联到目标数据库
        
        参数:
            group_id: 组ID
        
        返回:
            同步的记录数
        """
        cursor_src = self.get_source_cursor()
        cursor_tgt = self.get_target_cursor()
        
        try:
            # 从源数据库获取组的所有阶段关联
            cursor_src.execute("""
                SELECT * FROM hs_groups_stage 
                WHERE groups_id = %s
            """, (group_id,))
            stage_links = cursor_src.fetchall()
            
            if not stage_links:
                print(f"  组(ID={group_id})没有阶段关联")
                return 0
            
            print(f"\n  找到 {len(stage_links)} 条组阶段关联记录，开始同步...")
            
            synced_count = 0
            skipped_count = 0
            updated_count = 0
            
            for link in stage_links:
                link_dict = dict(link)
                
                # 检查组阶段关联是否已存在
                cursor_tgt.execute("""
                    SELECT id FROM hs_groups_stage 
                    WHERE groups_id = %s AND stage_id = %s
                """, (link_dict['groups_id'], link_dict.get('stage_id', 0)))
                
                exists = cursor_tgt.fetchone()
                
                if exists:
                    if self.sync_strategy == 'skip':
                        skipped_count += 1
                        continue
                    else:
                        # 更新已有记录
                        self._update_record(cursor_tgt, 'hs_groups_stage', link_dict)
                        updated_count += 1
                        continue
                
                # 获取hs_groups_stage表的所有列名
                cursor_tgt.execute("""
                    SELECT column_name 
                    FROM information_schema.columns 
                    WHERE table_name = 'hs_groups_stage' 
                    ORDER BY ordinal_position
                """)
                columns = [row['column_name'] for row in cursor_tgt.fetchall()]
                
                # 构建INSERT语句
                filtered_columns = [col for col in columns if col in link_dict]
                columns_str = ', '.join(filtered_columns)
                placeholders = ', '.join(['%s'] * len(filtered_columns))
                values = [link_dict[col] for col in filtered_columns]
                
                sql = f"INSERT INTO hs_groups_stage ({columns_str}) VALUES ({placeholders})"
                cursor_tgt.execute(sql, values)
                synced_count += 1
            
            self.target_conn.commit()
            
            if self.sync_strategy == 'update':
                print(f"  ✓ 新增: {synced_count} 条, 更新: {updated_count} 条, 跳过: {skipped_count} 条")
            else:
                print(f"  ✓ 新增: {synced_count} 条, 跳过: {skipped_count} 条")
            
            return synced_count + updated_count
            
        except Exception as e:
            self.target_conn.rollback()
            print(f"✗ 组阶段关联同步失败: {e}")
            raise
        finally:
            cursor_src.close()
            cursor_tgt.close()
    
    def _sync_stages_by_group(self, group_id):
        """
        通过组ID同步相关阶段到目标数据库
        
        参数:
            group_id: 组ID
        
        返回:
            同步的记录数
        """
        cursor_src = self.get_source_cursor()
        cursor_tgt = self.get_target_cursor()
        
        try:
            # 从源数据库获取组关联的所有阶段
            cursor_src.execute("""
                SELECT hs.* 
                FROM hs_stage hs
                WHERE hs.id IN (
                    SELECT DISTINCT hgs.stage_id 
                    FROM hs_groups_stage hgs 
                    WHERE hgs.groups_id = %s
                )
            """, (group_id,))
            stages = cursor_src.fetchall()
            
            if not stages:
                print(f"  组(ID={group_id})没有关联的阶段")
                return 0
            
            print(f"\n  找到 {len(stages)} 条阶段记录，开始同步...")
            
            synced_count = 0
            skipped_count = 0
            
            for stage in stages:
                stage_dict = dict(stage)
                
                # 检查阶段是否已存在
                cursor_tgt.execute("""
                    SELECT id FROM hs_stage WHERE id = %s
                """, (stage_dict['id'],))
                
                exists = cursor_tgt.fetchone()
                
                if exists:
                    skipped_count += 1
                    continue
                
                # 获取hs_stage表的所有列名
                cursor_tgt.execute("""
                    SELECT column_name 
                    FROM information_schema.columns 
                    WHERE table_name = 'hs_stage' 
                    ORDER BY ordinal_position
                """)
                columns = [row['column_name'] for row in cursor_tgt.fetchall()]
                
                # 构建INSERT语句
                filtered_columns = [col for col in columns if col in stage_dict]
                columns_str = ', '.join(filtered_columns)
                placeholders = ', '.join(['%s'] * len(filtered_columns))
                values = [stage_dict[col] for col in filtered_columns]
                
                sql = f"INSERT INTO hs_stage ({columns_str}) VALUES ({placeholders})"
                cursor_tgt.execute(sql, values)
                synced_count += 1
            
            self.target_conn.commit()
            
            print(f"  ✓ 新增: {synced_count} 条, 跳过: {skipped_count} 条")
            
            return synced_count
            
        except Exception as e:
            self.target_conn.rollback()
            print(f"✗ 阶段同步失败: {e}")
            raise
        finally:
            cursor_src.close()
            cursor_tgt.close()
    
    def _sync_recipel_cycles_by_group(self, group_id):
        """
        通过组ID同步相关配方周期到目标数据库
        
        参数:
            group_id: 组ID
        
        返回:
            同步的记录数
        """
        cursor_src = self.get_source_cursor()
        cursor_tgt = self.get_target_cursor()
        
        try:
            # 从源数据库获取组关联的所有配方周期
            cursor_src.execute("""
                SELECT hrc.* 
                FROM hs_recipel_cycle hrc
                WHERE hrc.id IN (
                    SELECT DISTINCT hs.temp_id 
                    FROM hs_stage hs
                    INNER JOIN hs_groups_stage hgs ON hs.id = hgs.stage_id
                    WHERE hgs.groups_id = %s AND hs.temp_id IS NOT NULL
                )
            """, (group_id,))
            cycles = cursor_src.fetchall()
            
            if not cycles:
                print(f"  组(ID={group_id})没有关联的配方周期")
                return 0
            
            print(f"\n  找到 {len(cycles)} 条配方周期记录，开始同步...")
            
            synced_count = 0
            skipped_count = 0
            
            for cycle in cycles:
                cycle_dict = dict(cycle)
                
                # 检查配方周期是否已存在
                cursor_tgt.execute("""
                    SELECT id FROM hs_recipel_cycle WHERE id = %s
                """, (cycle_dict['id'],))
                
                exists = cursor_tgt.fetchone()
                
                if exists:
                    skipped_count += 1
                    continue
                
                # 获取hs_recipel_cycle表的所有列名
                cursor_tgt.execute("""
                    SELECT column_name 
                    FROM information_schema.columns 
                    WHERE table_name = 'hs_recipel_cycle' 
                    ORDER BY ordinal_position
                """)
                columns = [row['column_name'] for row in cursor_tgt.fetchall()]
                
                # 构建INSERT语句
                filtered_columns = [col for col in columns if col in cycle_dict]
                columns_str = ', '.join(filtered_columns)
                placeholders = ', '.join(['%s'] * len(filtered_columns))
                values = []
                for col in filtered_columns:
                    val = cycle_dict[col]
                    # 如果值是字典或列表类型，转换为JSON字符串
                    if isinstance(val, (dict, list)):
                        import json
                        val = json.dumps(val, ensure_ascii=False)
                    values.append(val)
                
                sql = f"INSERT INTO hs_recipel_cycle ({columns_str}) VALUES ({placeholders})"
                cursor_tgt.execute(sql, values)
                synced_count += 1
            
            self.target_conn.commit()
            
            print(f"  ✓ 新增: {synced_count} 条, 跳过: {skipped_count} 条")
            
            return synced_count
            
        except Exception as e:
            self.target_conn.rollback()
            print(f"✗ 配方周期同步失败: {e}")
            raise
        finally:
            cursor_src.close()
            cursor_tgt.close()
    
    def _sync_recipels_by_group(self, group_id):
        """
        通过组ID同步相关配方到目标数据库
        
        参数:
            group_id: 组ID
        
        返回:
            同步的记录数
        """
        cursor_src = self.get_source_cursor()
        cursor_tgt = self.get_target_cursor()
        
        try:
            # 从源数据库获取组关联的所有配方
            cursor_src.execute("""
                SELECT hr.* 
                FROM hs_recipel hr
                WHERE hr.cycle_id IN (
                    SELECT DISTINCT hrc.id 
                    FROM hs_recipel_cycle hrc
                    INNER JOIN hs_stage hs ON hs.temp_id = hrc.id
                    INNER JOIN hs_groups_stage hgs ON hs.id = hgs.stage_id
                    WHERE hgs.groups_id = %s
                )
            """, (group_id,))
            recipels = cursor_src.fetchall()
            
            if not recipels:
                print(f"  组(ID={group_id})没有关联的配方")
                return 0
            
            print(f"\n  找到 {len(recipels)} 条配方记录，开始同步...")
            
            synced_count = 0
            skipped_count = 0
            
            for recipel in recipels:
                recipel_dict = dict(recipel)
                
                # 检查配方是否已存在
                cursor_tgt.execute("""
                    SELECT id FROM hs_recipel WHERE id = %s
                """, (recipel_dict['id'],))
                
                exists = cursor_tgt.fetchone()
                
                if exists:
                    skipped_count += 1
                    continue
                
                # 获取hs_recipel表的所有列名
                cursor_tgt.execute("""
                    SELECT column_name 
                    FROM information_schema.columns 
                    WHERE table_name = 'hs_recipel' 
                    ORDER BY ordinal_position
                """)
                columns = [row['column_name'] for row in cursor_tgt.fetchall()]
                
                # 构建INSERT语句
                filtered_columns = [col for col in columns if col in recipel_dict]
                columns_str = ', '.join(filtered_columns)
                placeholders = ', '.join(['%s'] * len(filtered_columns))
                values = []
                for col in filtered_columns:
                    val = recipel_dict[col]
                    # 如果值是字典或列表类型，转换为JSON字符串
                    if isinstance(val, (dict, list)):
                        import json
                        val = json.dumps(val, ensure_ascii=False)
                    values.append(val)
                
                sql = f"INSERT INTO hs_recipel ({columns_str}) VALUES ({placeholders})"
                cursor_tgt.execute(sql, values)
                synced_count += 1
            
            self.target_conn.commit()
            
            print(f"  ✓ 新增: {synced_count} 条, 跳过: {skipped_count} 条")
            
            return synced_count
            
        except Exception as e:
            self.target_conn.rollback()
            print(f"✗ 配方同步失败: {e}")
            raise
        finally:
            cursor_src.close()
            cursor_tgt.close()


def main():
    """主函数"""
    # 源数据库配置 (192.168.1.198)
    source_config = {
        'host': '192.168.1.198',
        'port': 55432,  # 请根据实际端口修改
        'dbname': 'support',  # 请修改为实际数据库名
        'user': 'postgres',
        'password': 'hsrg8888'  # 请修改为实际密码
    }
    
    # 目标数据库配置 (192.168.1.204)
    target_config = {
        'host': '192.168.1.204',
        'port': 55432,  # 请根据实际端口修改
        'dbname': 'support',  # 请修改为实际数据库名
        'user': 'postgres',
        'password': 'hsrg8888'  # 请修改为实际密码
    }
    
    # 要同步的组ID
    group_id = input("请输入要同步的组ID: ").strip()
    
    if not group_id:
        print("✗ 组ID不能为空")
        return
    
    # 创建同步工具并执行同步
    syncer = BusinessDataSyncTool(source_config, target_config)
    syncer.sync_business_by_group_id(group_id)


if __name__ == '__main__':
    main()
