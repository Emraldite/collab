import pyodbc
from dataclasses import dataclass
from datetime import date, datetime

from logger import Logger

logger = Logger.get_logger()


@dataclass

# sql
# SELECT [Service Order Number],[Request],[Service Address],[City Name],[state],[zip code], [AccountNo],[BillTo],[BILLToPhone],[MoveInCustID],[MoveInCustomer],
# [MoveInPhone],[MoveInPhone2],[CycleID],[RouteID],[MtrSerialNumber],[MXU],[LastRead],[DtLstRead],[PreviousReading],[DateCreated],
# [Status],[comments],[ScheduledDate] FROM [YLWD_Intranet].[dbo].[CSM_PendingServiceOrders]
#
class PendingOrder:
    order_number: str
    request_type: str
    service_address: str
    city: str
    state: str
    zip: str
    account_number: str
    bill_to: str
    bill_to_phone: str
    move_in_customer_id: str
    move_in_customer: str
    move_in_phone: str
    move_in_phone2: str
    cycle_id: str
    route_id: str
    mtr_serial_number: str
    mxu: str
    last_read: int
    dt_last_read: date
    previous_reading: int
    date_created: date
    status: str
    comments: str
    scheduled_date: date


class DBClient():
    def __init__(self, conn_config):
        self.config = conn_config
        self.connection = self._connect(conn_config)

    def _connect(self, config):
        instance = config["instance"]
        database = config["database"]
        username = config["username"]
        password = config["password"]
        conn_str = (
            "DRIVER={ODBC Driver 18 for SQL Server};"
            f"SERVER={instance};"
            f"DATABASE={database};"
            f"UID={username};"
            f"PWD={password};"
            "Encrypt=yes;"
            "TrustServerCertificate=yes;"
        )

        try:
            conn = pyodbc.connect(conn_str, timeout=5)
            # cur = conn.cursor()
            # cur.execute("SELECT @@VERSION")
            # print(cur.fetchone())
            if conn:
                logger.info("Database Connected!")
                return conn
            else:
                logger.error("Databse connection failed!")
                
        except Exception as e:
            logger.error(e)
            return None

    def fetch_pending_orders(self) -> list[PendingOrder]:
        database = self.config["database"]
        schema = self.config["schema"]
        table = self.config["order_table"]
        sql = f'''
            SELECT [Service Order Number] AS order_number,[Request] as request_type,[Service Address] as service_address,[City Name] as city, [State] as state, [Zip Code] as zip, 
            [AccountNo] as account_number,[BillTo] as bill_to, [BILLToPhone] as bill_to_phone, [MoveInCustID] as move_in_customer_id, [MoveInCustomer] as move_in_customer, 
            [MoveInPhone] as move_in_phone, [MoveInPhone2] as move_in_phone2, [CycleID] as cycle_id,[RouteID] as route_id, [MtrSerialNumber] as mtr_serial_number, [MXU] as mxu, 
            [LastRead] as last_read,[DtLstRead] as dt_last_read, [PreviousReading] as previous_reading, [DateCreated] as date_created, 
            [Status] as status,[comments] as comments, [ScheduledDate] as scheduled_date FROM [{database}].[{schema}].[{table}]
            '''
        cursor = self.connection.cursor()
        cursor.execute(sql)
        orders = []
        for row in cursor.fetchall():
            orders.append(
                PendingOrder(
                    order_number = (row.order_number or "").strip(),
                    request_type = (row.request_type or "").strip().upper(),
                    service_address = (row.service_address or "").strip(),
                    city = (row.city or "").strip(),
                    state = (row.state or "").strip(),
                    zip = (row.zip or "").strip(),
                    account_number = (row.account_number or "").strip(),
                    bill_to = (row.bill_to or "").strip(),
                    bill_to_phone = (row.bill_to_phone or "").strip(),
                    move_in_customer_id = (row.move_in_customer_id or "").strip(),
                    move_in_customer = (row.move_in_customer or "").strip(),
                    move_in_phone = (row.move_in_phone or "").strip(),
                    move_in_phone2 = (row.move_in_phone2 or "").strip(),
                    cycle_id = (row.cycle_id or "").strip(), 
                    route_id = (row.route_id or "").strip(),
                    mtr_serial_number = (row.mtr_serial_number or "").strip(),
                    mxu = (row.mxu or "").strip(),
                    last_read = int(row.last_read) if row.last_read else 0,
                    dt_last_read = datetime.strftime(row.dt_last_read, "%Y-%m-%d"),
                    previous_reading = int(row.previous_reading) if row.previous_reading else 0,
                    date_created = datetime.strftime(row.date_created, "%Y-%m-%d"),
                    status = (row.status or "").strip(),
                    comments = (row.comments or "").strip(),
                    scheduled_date = datetime.strftime(row.scheduled_date, "%Y-%m-%d")
                )

            )
        return orders
        

    def fetch_cancelled_orders(self) -> dict[str, str]: 
        '''
        Query the database view Order Details to check if there is any cancelled order since last run
        Output: a dictionary of order_number and request id (problem in Cogsdale)
        '''
        database = self.config["database"]
        schema = self.config["schema"]
        table = self.config["detail_table"]
        sql = f'''
            SELECT [Service Order Number] AS order_number, [Request ID] as problem from [{database}].[{schema}].[{table}]
            WHERE Status = 'Canceled'
            '''
        cursor = self.connection.cursor()
        cursor.execute(sql)
        orders = []
        
        for row in cursor.fetchall():
            order={}
            order[row[0]] = row[1]
            orders.append(order)
        return orders

    def fetch_rescheduled_orders(self) -> dict[str, str]: 
        '''
        Query the database view Order Details to check if there is any rescheduled order since last run
        Output: a tuple of order_number, request id (problem in Cogsdale) and Rescheduled date
        '''
        database = self.config["database"]
        schema = self.config["schema"]
        table = self.config["detail_table"]
        sql = f'''
            SELECT [Service Order Number] AS order_number, [Request ID] as problem, [Rescheduled Date] as rescheduled_date from [{database}].[{schema}].[{table}]
            WHERE [Rescheduled Date] > '2025-01-01'
            '''
        cursor = self.connection.cursor()
        cursor.execute(sql)
        orders = []
        orders = cursor.fetchall()
        return orders
        
if __name__ == "__main__":
    cfg = {
        "instance": "172.20.1.76",
        "database": "YLWD_Intranet",
        "username": "sa",
        "password": "system30",
        "schema": "dbo",
        "order_table": "CSM_PendingServiceOrders"
    }

    db = DBClient(cfg)
    pending_orders = db.fetch_pending_orders(cfg)
    print(f"Fetched {len(pending_orders)} orders")
    print(pending_orders[0])
