"""
描述:
   大屏数据同步脚本 - 将指定大屏及其配置从源数据库同步到目标数据库
   同步内容:
     1. hs_screen - 大屏表
     2. hs_screen_item - 大屏项表
     3. hs_statistics_model - 统计模型表
    同步策略: 如果目标数据库已存在则更新，不存在则插入
创建人:
"""

import psycopg2
import psycopg2.extras
from datetime import datetime


class ScreenSyncTool:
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
    
    def sync_screen_by_identifier(self, screen_identifier):
        """
        根据大屏标识同步大屏及其配置
        
        参数:
            screen_identifier: 大屏标识(可以是ID或名称)
        """
        print("=" * 60)
        print("PostgreSQL 大屏定向同步工具")
        print("=" * 60)
        print(f"源数据库: {self.source_config['host']}:{self.source_config['port']}/{self.source_config['dbname']}")
        print(f"目标数据库: {self.target_config['host']}:{self.target_config['port']}/{self.target_config['dbname']}")
        print(f"大屏标识: {screen_identifier}")
        print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 60)
        
        try:
            # 连接数据库
            self.connect_databases()
            
            # 查找大屏
            screen_data = self._find_screen(screen_identifier)
            
            if not screen_data:
                print(f"\n✗ 未找到标识为 '{screen_identifier}' 的大屏")
                return False
            
            print(f"\n✓ 找到大屏: ID={screen_data['id']}, 名称={screen_data.get('name', 'N/A')}")
            
            # 同步大屏
            screen_synced = self._sync_screen(screen_data)
            
            if screen_synced is not None:
                # 同步大屏项和统计模型
                item_count, model_count = self._sync_screen_items(screen_data['id'])
                print(f"\n✓ 大屏项同步完成，共同步 {item_count} 条大屏项记录")
                print(f"✓ 统计模型同步完成，共同步 {model_count} 条统计模型记录")
            
            print("\n" + "=" * 60)
            print("✓ 大屏同步完成!")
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
    
    def _find_screen(self, screen_identifier):
        """
        根据标识查找大屏
        
        参数:
            screen_identifier: 大屏标识(可以是ID或名称)
        
        返回:
            大屏数据字典，未找到返回None
        """
        cursor_src = self.get_source_cursor()
        
        try:
            # 尝试按ID查找
            cursor_src.execute("SELECT * FROM hs_screen WHERE id = %s", (screen_identifier,))
            screen = cursor_src.fetchone()
            
            # 如果按ID没找到，尝试按名称查找
            if not screen:
                cursor_src.execute("SELECT * FROM hs_screen WHERE name = %s",
                                  (screen_identifier,))
                screen = cursor_src.fetchone()
            
            if screen:
                return dict(screen)
            return None
            
        except Exception as e:
            print(f"✗ 查找大屏失败: {e}")
            raise
        finally:
            cursor_src.close()
    
    def _sync_screen(self, screen_data):
        """
        同步大屏到目标数据库（存在则更新，不存在则插入）
        
        参数:
            screen_data: 大屏数据字典
        
        返回:
            True-新插入, False-已更新
        """
        cursor_tgt = self.get_target_cursor()
        
        try:
            # 获取hs_screen表的所有列名
            cursor_tgt.execute("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'hs_screen' 
                ORDER BY ordinal_position
            """)
            columns = [row['column_name'] for row in cursor_tgt.fetchall()]
            
            filtered_columns = [col for col in columns if col in screen_data]
            values = [screen_data[col] for col in filtered_columns]
            
            # 检查大屏是否已存在
            cursor_tgt.execute("SELECT id FROM hs_screen WHERE id = %s", (screen_data['id'],))
            exists = cursor_tgt.fetchone()
            
            if exists:
                set_clause = ', '.join([f"{col} = %s" for col in filtered_columns if col != 'id'])
                set_values = [screen_data[col] for col in filtered_columns if col != 'id']
                sql = f"UPDATE hs_screen SET {set_clause} WHERE id = %s"
                cursor_tgt.execute(sql, set_values + [screen_data['id']])
                self.target_conn.commit()
                print(f"\n✓ 大屏已更新: ID={screen_data['id']}")
                return False
            
            columns_str = ', '.join(filtered_columns)
            placeholders = ', '.join(['%s'] * len(filtered_columns))
            sql = f"INSERT INTO hs_screen ({columns_str}) VALUES ({placeholders})"
            cursor_tgt.execute(sql, values)
            self.target_conn.commit()
            
            print(f"\n✓ 大屏已新增: ID={screen_data['id']}")
            return True
            
        except Exception as e:
            self.target_conn.rollback()
            print(f"✗ 大屏同步失败: {e}")
            raise
        finally:
            cursor_tgt.close()
    
    def _sync_screen_items(self, screen_id):
        """
        同步大屏项到目标数据库
        
        参数:
            screen_id: 大屏ID
        
        返回:
            (大屏项记录数, 统计模型记录数)
        """
        cursor_src = self.get_source_cursor()
        cursor_tgt = self.get_target_cursor()
        
        try:
            # 从源数据库获取大屏的所有大屏项
            cursor_src.execute("""
                SELECT * FROM hs_screen_item 
                WHERE screen_id = %s
            """, (screen_id,))
            items = cursor_src.fetchall()
            
            if not items:
                print(f"  大屏(ID={screen_id})没有大屏项配置")
                return 0, 0
            
            print(f"\n  找到 {len(items)} 条大屏项记录，开始同步...")
            
            synced_count = 0
            updated_count = 0
            model_ids = []
            
            # 获取hs_screen_item表的所有列名（只查一次）
            cursor_tgt.execute("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'hs_screen_item' 
                ORDER BY ordinal_position
            """)
            item_columns = [row['column_name'] for row in cursor_tgt.fetchall()]
            
            for item in items:
                item_dict = dict(item)
                model_id = item_dict.get('model_id')
                
                if model_id:
                    model_ids.append(model_id)
                
                # 检查大屏项是否已存在
                cursor_tgt.execute("""
                    SELECT id FROM hs_screen_item 
                    WHERE id = %s
                """, (item_dict['id'],))
                
                exists = cursor_tgt.fetchone()
                
                filtered_columns = [col for col in item_columns if col in item_dict]
                
                if exists:
                    set_clause = ', '.join([f"{col} = %s" for col in filtered_columns if col != 'id'])
                    set_values = [item_dict[col] for col in filtered_columns if col != 'id']
                    sql = f"UPDATE hs_screen_item SET {set_clause} WHERE id = %s"
                    cursor_tgt.execute(sql, set_values + [item_dict['id']])
                    updated_count += 1
                else:
                    columns_str = ', '.join(filtered_columns)
                    placeholders = ', '.join(['%s'] * len(filtered_columns))
                    values = [item_dict[col] for col in filtered_columns]
                    sql = f"INSERT INTO hs_screen_item ({columns_str}) VALUES ({placeholders})"
                    cursor_tgt.execute(sql, values)
                    synced_count += 1
            
            self.target_conn.commit()
            
            print(f"  ✓ 新增: {synced_count} 条, 更新: {updated_count} 条")
            
            # 同步相关的hs_statistics_model数据
            model_synced = 0
            if model_ids:
                model_synced = self._sync_statistics_models(model_ids)
                print(f"✓ 统计模型同步完成，共同步 {model_synced} 条统计模型记录")
            
            return synced_count, model_synced
            
        except Exception as e:
            self.target_conn.rollback()
            print(f"✗ 大屏项同步失败: {e}")
            raise
        finally:
            cursor_src.close()
            cursor_tgt.close()

    def _sync_statistics_models(self, model_ids):
        """
        同步统计模型到目标数据库
        
        参数:
            model_ids: 统计模型ID列表
        
        返回:
            同步的模型记录数
        """
        cursor_src = self.get_source_cursor()
        cursor_tgt = self.get_target_cursor()
        
        try:
            # 从源数据库获取所有相关的统计模型
            placeholders = ', '.join(['%s'] * len(model_ids))
            query = f"SELECT * FROM hs_statistics_model WHERE id IN ({placeholders})"
            cursor_src.execute(query, model_ids)
            models = cursor_src.fetchall()
            
            if not models:
                print(f"  未找到统计模型数据")
                return 0
            
            print(f"  找到 {len(models)} 条统计模型记录，开始同步...")
            
            synced_count = 0
            updated_count = 0
            
            # 获取hs_statistics_model表的所有列名（只查一次）
            cursor_tgt.execute("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'hs_statistics_model' 
                ORDER BY ordinal_position
            """)
            model_columns = [row['column_name'] for row in cursor_tgt.fetchall()]
            
            for model in models:
                model_dict = dict(model)
                
                # 检查统计模型是否已存在
                cursor_tgt.execute("""
                    SELECT id FROM hs_statistics_model WHERE id = %s
                """, (model_dict['id'],))
                
                exists = cursor_tgt.fetchone()
                
                filtered_columns = [col for col in model_columns if col in model_dict]
                
                if exists:
                    set_clause = ', '.join([f"{col} = %s" for col in filtered_columns if col != 'id'])
                    set_values = [model_dict[col] for col in filtered_columns if col != 'id']
                    sql = f"UPDATE hs_statistics_model SET {set_clause} WHERE id = %s"
                    cursor_tgt.execute(sql, set_values + [model_dict['id']])
                    updated_count += 1
                else:
                    columns_str = ', '.join(filtered_columns)
                    placeholders = ', '.join(['%s'] * len(filtered_columns))
                    values = [model_dict[col] for col in filtered_columns]
                    sql = f"INSERT INTO hs_statistics_model ({columns_str}) VALUES ({placeholders})"
                    cursor_tgt.execute(sql, values)
                    synced_count += 1
            
            self.target_conn.commit()
            
            print(f"  ✓ 新增: {synced_count} 条, 更新: {updated_count} 条")
            
            return synced_count + updated_count
            
        except Exception as e:
            self.target_conn.rollback()
            print(f"✗ 统计模型同步失败: {e}")
            raise
        finally:
            cursor_src.close()
            cursor_tgt.close()


def main():
    """主函数"""
    # 源数据库配置
    source_config = {
        'host': '192.168.1.198',
        'port': 55432,  # 请根据实际端口修改
        'dbname': 'support',  # 请修改为实际数据库名
        'user': 'postgres',
        'password': 'hsrg8888'  # 请修改为实际密码
    }
    
    # 目标数据库配置
    target_config = {
        'host': '192.168.1.204',
        'port': 55432,  # 请根据实际端口修改
        'dbname': 'support',  # 请修改为实际数据库名
        'user': 'postgres',
        'password': 'hsrg8888'  # 请修改为实际密码
    }
    while True:
        # 要同步的大屏标识(可以是ID或名称)
        screen_identifier = input("请输入要同步的大屏标识(ID/名称): ").strip()

        if not screen_identifier:
            print("✗ 大屏标识不能为空")
            return

        # 创建同步工具并执行同步
        syncer = ScreenSyncTool(source_config, target_config)
        syncer.sync_screen_by_identifier(screen_identifier)


if __name__ == '__main__':
    main()
