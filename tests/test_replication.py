import pymysql
import time

def test_replication():
    print("[*] Probando replicación en tiempo real Master -> Slave...")
    
    # 1. Insertar registro en mysql-master
    try:
        master_conn = pymysql.connect(
            host='127.0.0.1',
            port=33066,
            user='root',
            password='root_password',
            database='tareas_db',
            autocommit=True
        )
        with master_conn.cursor() as cursor:
            # Crear un código único con timestamp
            unique_code = f"EST_REPL_{int(time.time())}"
            sql_insert = """
                INSERT INTO estudiantes (codigo, nombre, email, password_hash)
                VALUES (%s, %s, %s, 'hash_test_replication');
            """
            cursor.execute(sql_insert, (unique_code, "Estudiante Replica Test", f"{unique_code}@test.com"))
            print(f"  [+] Registro insertado en MASTER (código: {unique_code}).")
        master_conn.close()
    except Exception as e:
        print(f"  [-] Error al insertar en Master: {e}")
        return False

    # 2. Esperar 1 segundo para la sincronización del binlog
    time.sleep(1)

    # 3. Consultar registro en mysql-slave (Read-Only)
    try:
        slave_conn = pymysql.connect(
            host='127.0.0.1',
            port=33067,
            user='root',
            password='root_password',
            database='tareas_db'
        )
        with slave_conn.cursor() as cursor:
            sql_select = "SELECT id, codigo, nombre FROM estudiantes WHERE codigo = %s;"
            cursor.execute(sql_select, (unique_code,))
            result = cursor.fetchone()
            if result:
                print(f"  [SUCCESS] Registro encontrado en SLAVE: ID={result[0]}, Código={result[1]}, Nombre={result[2]}")
                slave_conn.close()
                return True
            else:
                print("  [-] Error: El registro no fue encontrado en la base de datos Slave.")
                slave_conn.close()
                return False
    except Exception as e:
        print(f"  [-] Error al consultar en Slave: {e}")
        return False

if __name__ == '__main__':
    success = test_replication()
    if not success:
        exit(1)
