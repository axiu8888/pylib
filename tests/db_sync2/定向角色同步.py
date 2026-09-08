"""
描述:
   定向角色同步脚本 - 将指定角色及其菜单权限从源数据库同步到目标数据库
   同步内容:
     1. sys_role - 角色表
     2. sys_role_permission - 角色菜单权限表
   同步策略: 如果目标数据库已存在则跳过
创建人:
"""

import psycopg2
import psycopg2.extras
from datetime import datetime


class RoleSyncTool:
    def __init__(self, source_config, target_config):
        """
        初始化同步工具
        
        参数:
            source_config: 源数据库配置字典 {host, port, dbname, user, password}
            target_config: 目标数据库配置字典 {host, port, dbname, user, password}
        """
        self.source_config = source_config
        self.target_config = target_config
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
    
    def sync_role_by_identifier(self, role_identifier):
        """
        根据角色标识同步角色及其权限
        
        参数:
            role_identifier: 角色标识（可以是角色ID或角色编码）
        """
        print("=" * 60)
        print("PostgreSQL 角色定向同步工具")
        print("=" * 60)
        print(f"源数据库: {self.source_config['host']}:{self.source_config['port']}/{self.source_config['dbname']}")
        print(f"目标数据库: {self.target_config['host']}:{self.target_config['port']}/{self.target_config['dbname']}")
        print(f"角色标识: {role_identifier}")
        print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 60)
        
        try:
            # 连接数据库
            self.connect_databases()
            
            # 查找角色
            role_data = self._find_role(role_identifier)
            
            if not role_data:
                print(f"\n✗ 未找到标识为 '{role_identifier}' 的角色")
                return False
            
            print(f"\n✓ 找到角色: ID={role_data['id']}, 名称={role_data.get('name', 'N/A')}, 编码={role_data.get('code', 'N/A')}")
            
            # 同步角色
            role_synced = self._sync_role(role_data)
            
            # if role_synced:
                # 同步角色权限
            permission_count = self._sync_role_permissions(role_data['id'])
            print(f"\n✓ 角色权限同步完成，共同步 {permission_count} 条权限记录")
            # 同步业务数据规则
            rule_count = self._sync_business_data_rules(role_data['id'])
            print(f"✓ 业务数据规则同步完成，共同步 {rule_count} 条规则记录")
            # else:
            #     print(f"\n⚠ 角色已存在，跳过权限和业务数据规则同步")
            
            print("\n" + "=" * 60)
            print("✓ 角色同步完成!")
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
    
    def _find_role(self, role_identifier):
        """
        根据标识查找角色
        
        参数:
            role_identifier: 角色标识（可以是ID或编码）
        
        返回:
            角色数据字典，未找到返回None
        """
        cursor_src = self.get_source_cursor()
        
        try:
            # 尝试按ID查找
            cursor_src.execute("SELECT * FROM sys_role WHERE id = %s", (role_identifier,))
            role = cursor_src.fetchone()
            
            # 如果按ID没找到，尝试按编码查找
            if not role:
                cursor_src.execute("SELECT * FROM sys_role WHERE role_code = %s OR role_name = %s",
                                  (role_identifier, role_identifier))
                role = cursor_src.fetchone()
            
            if role:
                return dict(role)
            return None
            
        except Exception as e:
            print(f"✗ 查找角色失败: {e}")
            raise
        finally:
            cursor_src.close()
    
    def _sync_role(self, role_data):
        """
        同步角色到目标数据库
        
        参数:
            role_data: 角色数据字典
        
        返回:
            True-新插入, False-已存在跳过
        """
        cursor_tgt = self.get_target_cursor()
        
        try:
            # 检查角色是否已存在
            cursor_tgt.execute("SELECT id FROM sys_role WHERE id = %s", (role_data['id'],))
            exists = cursor_tgt.fetchone()
            
            if exists:
                print(f"\n⚠ 角色(ID={role_data['id']})已存在于目标数据库，跳过")
                return False
            
            # 获取sys_role表的所有列名
            cursor_tgt.execute("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'sys_role' 
                ORDER BY ordinal_position
            """)
            columns = [row['column_name'] for row in cursor_tgt.fetchall()]
            
            # 构建INSERT语句
            filtered_columns = [col for col in columns if col in role_data]
            columns_str = ', '.join(filtered_columns)
            placeholders = ', '.join(['%s'] * len(filtered_columns))
            values = [role_data[col] for col in filtered_columns]
            
            sql = f"INSERT INTO sys_role ({columns_str}) VALUES ({placeholders})"
            cursor_tgt.execute(sql, values)
            self.target_conn.commit()
            
            print(f"\n✓ 角色同步成功: ID={role_data['id']}")
            return True
            
        except Exception as e:
            self.target_conn.rollback()
            print(f"✗ 角色同步失败: {e}")
            raise
        finally:
            cursor_tgt.close()
    
    def _sync_role_permissions(self, role_id):
        """
        同步角色权限到目标数据库
        
        参数:
            role_id: 角色ID
        
        返回:
            同步的权限记录数
        """
        cursor_src = self.get_source_cursor()
        cursor_tgt = self.get_target_cursor()
        
        try:
            # 从源数据库获取角色的所有权限
            cursor_src.execute("""
                SELECT * FROM sys_role_permission 
                WHERE role_id = %s
            """, (role_id,))
            permissions = cursor_src.fetchall()
            
            if not permissions:
                print(f"  角色(ID={role_id})没有权限配置")
                return 0
            
            print(f"\n  找到 {len(permissions)} 条权限记录，开始同步...")
            
            synced_count = 0
            skipped_count = 0
            permission_ids = []
            
            for perm in permissions:
                perm_dict = dict(perm)
                permission_id = perm_dict.get('permission_id')
                
                # 收集所有需要同步的permission_id
                if permission_id:
                    permission_ids.append(permission_id)
                
                # 检查权限是否已存在（根据role_id和menu_id判断）
                cursor_tgt.execute("""
                    SELECT id FROM sys_role_permission 
                    WHERE role_id = %s AND permission_id = %s
                """, (perm_dict['role_id'], perm_dict.get('permission_id', 0)))
                
                exists = cursor_tgt.fetchone()
                
                if exists:
                    skipped_count += 1
                    continue
                
                # 获取sys_role_permission表的所有列名
                cursor_tgt.execute("""
                    SELECT column_name 
                    FROM information_schema.columns 
                    WHERE table_name = 'sys_role_permission' 
                    ORDER BY ordinal_position
                """)
                columns = [row['column_name'] for row in cursor_tgt.fetchall()]
                
                # 构建INSERT语句
                filtered_columns = [col for col in columns if col in perm_dict]
                columns_str = ', '.join(filtered_columns)
                placeholders = ', '.join(['%s'] * len(filtered_columns))
                values = [perm_dict[col] for col in filtered_columns]
                
                sql = f"INSERT INTO sys_role_permission ({columns_str}) VALUES ({placeholders})"
                cursor_tgt.execute(sql, values)
                synced_count += 1
            
            self.target_conn.commit()
            
            print(f"  ✓ 新增: {synced_count} 条, 跳过: {skipped_count} 条")
            
            # 同步相关的sys_permission数据
            if permission_ids:
                permission_synced = self._sync_permissions(permission_ids)
                print(f"✓ 权限详情同步完成，共同步 {permission_synced} 条权限详情记录")
            
            return synced_count
            
        except Exception as e:
            self.target_conn.rollback()
            print(f"✗ 权限同步失败: {e}")
            raise
        finally:
            cursor_src.close()
            cursor_tgt.close()


    def _sync_permissions(self, permission_ids):
        """
        同步权限详情到目标数据库
        
        参数:
            permission_ids: 权限ID列表
        
        返回:
            同步的权限记录数
        """
        cursor_src = self.get_source_cursor()
        cursor_tgt = self.get_target_cursor()
        
        try:
            # 从源数据库获取所有相关的权限详情
            placeholders = ', '.join(['%s'] * len(permission_ids))
            query = f"SELECT * FROM sys_permission WHERE id IN ({placeholders})"
            cursor_src.execute(query, permission_ids)
            permissions = cursor_src.fetchall()
            
            if not permissions:
                print(f"  未找到权限详情数据")
                return 0
            
            print(f"  找到 {len(permissions)} 条权限详情记录，开始同步...")
            
            synced_count = 0
            skipped_count = 0
            
            for perm in permissions:
                perm_dict = dict(perm)
                
                # 检查权限详情是否已存在
                cursor_tgt.execute("""
                    SELECT id FROM sys_permission WHERE id = %s
                """, (perm_dict['id'],))
                
                exists = cursor_tgt.fetchone()
                
                if exists:
                    skipped_count += 1
                    continue
                
                # 获取sys_permission表的所有列名
                cursor_tgt.execute("""
                    SELECT column_name 
                    FROM information_schema.columns 
                    WHERE table_name = 'sys_permission' 
                    ORDER BY ordinal_position
                """)
                columns = [row['column_name'] for row in cursor_tgt.fetchall()]
                
                # 构建INSERT语句
                filtered_columns = [col for col in columns if col in perm_dict]
                columns_str = ', '.join(filtered_columns)
                placeholders = ', '.join(['%s'] * len(filtered_columns))
                values = [perm_dict[col] for col in filtered_columns]
                
                sql = f"INSERT INTO sys_permission ({columns_str}) VALUES ({placeholders})"
                cursor_tgt.execute(sql, values)
                synced_count += 1
            
            self.target_conn.commit()
            
            print(f"  ✓ 新增: {synced_count} 条, 跳过: {skipped_count} 条")
            
            return synced_count
            
        except Exception as e:
            self.target_conn.rollback()
            print(f"✗ 权限详情同步失败: {e}")
            raise
        finally:
            cursor_src.close()
            cursor_tgt.close()

    def _sync_business_data_rules(self, role_id):
        """
        同步业务数据规则到目标数据库
        
        参数:
            role_id: 角色ID
        
        返回:
            同步的规则记录数
        """
        cursor_src = self.get_source_cursor()
        cursor_tgt = self.get_target_cursor()
        
        try:
            # 从源数据库获取角色的所有业务数据规则（target_id=role_id 且 target_type='role'）
            cursor_src.execute("""
                SELECT * FROM sys_business_type_permission 
                WHERE target_id = %s AND target_type = 'role'
            """, (role_id,))
            rules = cursor_src.fetchall()
            
            if not rules:
                print(f"  角色(ID={role_id})没有业务数据规则配置")
                return 0
            
            print(f"\n  找到 {len(rules)} 条业务数据规则记录，开始同步...")
            
            synced_count = 0
            skipped_count = 0
            
            for rule in rules:
                rule_dict = dict(rule)
                
                # 检查规则是否已存在（根据target_id、target_type和其他唯一字段判断）
                cursor_tgt.execute("""
                    SELECT id FROM sys_business_type_permission 
                    WHERE target_id = %s AND target_type = %s AND business_id = %s
                """, (rule_dict['target_id'], rule_dict['target_type'], rule_dict.get('business_id', '')))
                
                exists = cursor_tgt.fetchone()
                
                if exists:
                    skipped_count += 1
                    continue
                
                # 获取sys_business_type_permission表的所有列名
                cursor_tgt.execute("""
                    SELECT column_name 
                    FROM information_schema.columns 
                    WHERE table_name = 'sys_business_type_permission' 
                    ORDER BY ordinal_position
                """)
                columns = [row['column_name'] for row in cursor_tgt.fetchall()]
                
                # 构建INSERT语句
                filtered_columns = [col for col in columns if col in rule_dict]
                columns_str = ', '.join(filtered_columns)
                placeholders = ', '.join(['%s'] * len(filtered_columns))
                values = [rule_dict[col] for col in filtered_columns]
                
                sql = f"INSERT INTO sys_business_type_permission ({columns_str}) VALUES ({placeholders})"
                cursor_tgt.execute(sql, values)
                synced_count += 1
            
            self.target_conn.commit()
            
            print(f"  ✓ 新增: {synced_count} 条, 跳过: {skipped_count} 条")
            
            return synced_count
            
        except Exception as e:
            self.target_conn.rollback()
            print(f"✗ 业务数据规则同步失败: {e}")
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
        # 'host': '8.147.62.193',
        'host': '39.98.251.12',
        'port': 55432,  # 请根据实际端口修改
        'dbname': 'support',  # 请修改为实际数据库名
        'user': 'postgres',
        'password': 'hsrg8888'  # 请修改为实际密码
    }
    
    # 要同步的角色标识（可以是角色ID、角色编码或角色名称）
    role_identifier = input("请输入要同步的角色标识(ID/编码/名称): ").strip()
    
    if not role_identifier:
        print("✗ 角色标识不能为空")
        return
    
    # 创建同步工具并执行同步
    syncer = RoleSyncTool(source_config, target_config)
    syncer.sync_role_by_identifier(role_identifier)


if __name__ == '__main__':
    main()
