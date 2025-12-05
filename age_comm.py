import json
from agent_res import out_put
import sqlite3
import pandas as pd

def age_out(area,service,time,req_id):
    try:
        out=out_put(area,service,time)
    # print(out)
    except:
        out='Engineers are not avialable currently'
        return out
    
    string=''
    stack=[]
    flag=0
    for i in out.split("names")[-1]:
        
        if i =="E":
            flag=1
        if flag==1:
            if i =='"':
                break
            stack.append(i)
    
    i_d=engineer_id=''.join(stack)
    
    def assign_engineer(db_path, request_id, engineer_id):
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
    
            query = """
            UPDATE service_requests
            SET assigned_engineer_id = ?, status = 'Assigned'
            WHERE request_id = ?;
            """
    
            cursor.execute(query, (engineer_id, request_id))
            conn.commit()
    
            if cursor.rowcount > 0:
                print(f"✔️ Request {request_id} successfully updated with Engineer {engineer_id} and status 'Assigned'.")
            else:
                print(f"⚠️ No matching request found for request_id {request_id}.")
    
        except Exception as e:
            print("❌ Error:", e)
    
        finally:
            conn.close()
    
    
    # ---- Example Usage ----
    db_path = "field_service_2.db"
    # request_id = 'REQGUP65Z'
    request_id = req_id
    # engineer_id = 'ENGJVE7'
    
    assign_engineer(db_path, request_id, engineer_id)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT request_id, assigned_engineer_id, status FROM service_requests WHERE request_id=?", (request_id,))
    print(cursor.fetchone())
    conn.close()
    
    conn = sqlite3.connect('field_service_2.db')
    df2 = pd.read_sql_query("SELECT * FROM engineers", conn)
    df2
    availability = df2[df2["engineer_id"] == i_d].iloc[0]
    return availability
