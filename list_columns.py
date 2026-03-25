import psycopg2

def list_columns():
    try:
        conn = psycopg2.connect(
            host='',
            dbname='',
            user='',
            password='',
            port=0000
        )
        cur = conn.cursor()
        cur.execute("SELECT column_name FROM information_schema.columns WHERE table_name='gastos'")
        cols = cur.fetchall()
        print([col[0] for col in cols])
        cur.close()
        conn.close()
    except Exception as e:
        print(f"Erro ao listar colunas: {e}")

if __name__ == '__main__':
    list_columns()
