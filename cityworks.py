import json, requests
from logger import Logger
from datetime import datetime, timedelta, date

logger = Logger.get_logger()

class CityworksClient():
    # a dictionary problem_desc_sid_dict to define the problem description: sid

    def __init__(self, api_config):
        self.services_url = api_config["services_url"]
        self.username = api_config["username"]
        password = api_config["password"]
        self.token = self._get_token(self.username, password)
        self.submit_to_sid = self._get_submit_to_sid()
        

    def _get_token(self, username, password):
        '''
        Get the Cityworks token
        Input: username, password
        Output: token as a string
        '''
        url = f"{self.services_url}/General/Authentication/Authenticate"
        auth_body = {"LoginName":username,"Password":password}
        payload = {'data': json.dumps(auth_body)}

        response = requests.post(url, data=payload)
        if response.status_code == 200:
            data = json.loads(response.text)
            if data["Status"] == 0 :
                logger.info(f"Get the token from Cityworks for the Login {username}")
                return data["Value"]["Token"]
            else:
                logger.error(f"Cityworks login failed!")
                return None
        else:
            logger.error(f"Cityworks login failed!")
            return None

    def _get_submit_to_sid(self):
        if self.token:
            url = f"{self.services_url}/AMS/Employee/All"
            payload = {'token': self.token}
            response = requests.post(url, data=payload)
            data = json.loads(response.text)
            employees = data['Value']
            SubmitToSid = None
            for e in employees:
                if e.get("LoginName").upper() == self.username.upper():
                    SubmitToSid = e.get("EmployeeSid")
                    break
            return SubmitToSid
        

    def get_problem_sid_from_problem_description(self, problem_desc:list[str])->dict[str:int]:
        '''
        Get the Problem SIDs from the list of problem description in Cityworks as we only create service requests for those problems
        Input: List of Problem Description from the Configuration File
        Output: Dictionary of the Problem Description and SID pair
        '''
        if self.token:
            url = f"{self.services_url}/AMS/ServiceRequest/Problems"
            payload = {'token': self.token}
            response = requests.post(url, data=payload)
            data = json.loads(response.text)
            problems = data["Value"]
            problem_sids_dict = {p["Description"]: p["ProblemSid"] for p in problems if p["Description"] in problem_desc}
            return problem_sids_dict
                
    def get_service_request_template_custom_fields(self, sid):
        '''
        
        '''
        if self.token:
            url = f"{self.services_url}/AMS/ServiceRequest/TemplateCustomFields"
            payload = {'token': self.token, 'data':json.dumps({"ProblemSid":sid})}
            response = requests.post(url, data = payload)
            data = json.loads(response.text)
            return (data["Value"])



    def get_cogsdale_order_number_from_cityworks(self, sids:list[int]) -> list[str]:
        '''
        Get the Cogsdale order number list in the past 90 days from Cityworks: if the order number exists, we would not create new service request for it.
        Input: List of the problem SIDs
        Output: List of Cogsdale order number
        '''
        if self.token:
            now = datetime.now()
            end_time = now.strftime("%Y-%m-%dT%H:%M:%S")
            past = now + timedelta(days=-90)
            begin_time = past.strftime("%Y-%m-%dT%H:%M:%S")
            url = f"{self.services_url}/AMS/ServiceRequest/Search"

            search_dict =  {
                    "ProblemSid":sids,
                    "Text19":["1"],
                    "DateTimeInitBegin": begin_time,
                    "DateTimeInitEnd": end_time
            }
            payload = {
                'token': self.token, 
                'data': json.dumps(search_dict)
                }
            #print(payload)
            response = requests.post(url, data=payload)
            data = json.loads(response.text)
            request_ids = data["Value"]

            # from the request IDs to get the cogsdale order number
            url = f"{self.services_url}/AMS/ServiceRequest/ByIds"
            search_dict = {
                "RequestIds": request_ids
            }
            payload = {
                'token': self.token, 
                'data': json.dumps(search_dict)
                }
            response = requests.post(url, data=payload)
            data = json.loads(response.text)
            tickets = data["Value"]
            order_numbers = [order["Text18"] for order in tickets]
            return (order_numbers)
    def create_service_requests(self, order_list:list[dict], mapping:dict[str,int]) -> list[int]:
        '''
        Create new service requests
        Input: the list of pending orders (list of a dictionary)
        Output: the request id of the newly created service requests
        '''
        if not self.token:
            logger.error(f"No valid token!")
            return 

        try:
            for order in order_list:
                problem_description = order.get("request_type").upper()
                sid = mapping[problem_description]
                custom_fields = self.get_service_request_template_custom_fields(sid)
                params = {}
                custom_field_values = {}
                for field in custom_fields:
                    if field["CustFieldName"] == "Cogsdale SO Number":
                        custom_field_values[field["CustFieldId"]] = order.get("order_number")
                    if field["CustFieldName"] == "Cogsdale  Request Type":
                        custom_field_values[field["CustFieldId"]] = order.get("request_type")
                    if field["CustFieldName"] == "Cogsdale Account Number":
                        custom_field_values[field["CustFieldId"]] = order.get("account_number")
                    if field["CustFieldName"] == "CycleID":
                        custom_field_values[field["CustFieldId"]] = order.get("cycle_id")
                    if field["CustFieldName"] == "RouteID":
                        custom_field_values[field["CustFieldId"]] = order.get("route_id")
                    if field["CustFieldName"] == "MtrSerialNumber":
                        custom_field_values[field["CustFieldId"]] = order.get("mtr_serial_number")
                    if field["CustFieldName"] == "MXU":
                        custom_field_values[field["CustFieldId"]] = order.get("mxu")
                    if field["CustFieldName"] == "LastRead":
                        custom_field_values[field["CustFieldId"]] = order.get("last_read")
                    if field["CustFieldName"] == "DtLastRead":
                        custom_field_values[field["CustFieldId"]] = order.get("dt_last_read")                                                                                                                                                                                            
                    if field["CustFieldName"] == "PreviousReading":
                        custom_field_values[field["CustFieldId"]] = order.get("previous_reading")
                    if field["CustFieldName"] == "Cogsdale Status":
                        custom_field_values[field["CustFieldId"]] = order.get("status")
                    if field["CustFieldName"] == "Cogsdale Schedule Date":
                        custom_field_values[field["CustFieldId"]] = order.get("scheduled_date")  

                ## Cityworks Fields
                params["Comments"] = order.get("comments")
                params["CustomFieldValues"] = custom_field_values
                params["Address"] = order.get("service_address")
                params["City"] = order.get("city")
                params["State"] = order.get("state")
                params["Zip"] = order.get("zip")
                params["GeocodeAddress"] = True
                params["Priority"] = 3
                params["Text19"] = "1" # Means this is an auto generated cogsdale request 
                params["Text18"] = order.get("order_number")
                params["ProblemSid"] = sid
                params["SubmitTo"] = self.submit_to_sid
                customer_name = order.get("bill_to")
                if customer_name:
                    params["CallerFirstName"] = customer_name.split()[0]
                    params["CallerLastName"] = customer_name.split()[-1]
                params["CallerWorkPhone"] = order.get("bill_to_phone") or ""
                params["CallerAcctNum"] = order.get("account_number") or ""

                #post method to create the service request
                url = f"{self.services_url}/Ams/ServiceRequest/Create"
                response = requests.post(url, data={"token": self.token, "data": json.dumps(params)})
                data = json.loads(response.text)
                requestId = data['Value']['RequestId']
                print(f"Request ID {requestId}")
                logger.info(f"Service request was created with RequestID {requestId}")
        except Exception as e:
            logger.error(e)
            return False
    
    def get_custom_fields_from_request_id(self, request_id:int):
        if self.token:
            url = f"{self.services_url}/AMS/ServiceRequest/CustomFields"
            payload = {'token': self.token, 'data':json.dumps({"requestids":[request_id]})}
            response = requests.post(url, data = payload)
            data = json.loads(response.text)
            return (data["Value"][str(request_id)])
        
    def close_service_requests(self, order_numbers:list[str])->bool:
        try:
            for order_number in order_numbers:
                url = f"{self.services_url}/Ams/ServiceRequest/Search"
                dict_search = {
                    "Text18": [order_number]
                    }
                response = requests.post(url, data={"token": self.token, "data": json.dumps(dict_search)})
                requestId = json.loads(response.text)["Value"]
                if len(requestId) > 0: # the Cogsdale order has a service request ID
                    logger.info(f"Cogsdale order number {order_number} has requestId {requestId[0]} in Cityworks.")
                    custom_fields = self.get_custom_fields_from_request_id(requestId[0])
                    custom_field_values = {}
                    for field in custom_fields:
                        if field["CustFieldName"] == "Cogsdale Status":
                            custom_field_values[field["CustFieldId"]] = 'Canceled'
                            break

                    url = f"{self.services_url}/Ams/ServiceRequest/Update"
                    params = {
                    "requestId": requestId,
                    "CustomFieldValues": custom_field_values
                    }
                    response = requests.post(url, data={"token": self.token, "data": json.dumps(params)})
                    logger.info(f"Service request {requestId} Cogsdale Status has been updated to 'Canceled'.")
                    # Close the SR
                    params = {}
                    params["Status"] = "Closed"
                    params["RequestIds"] = requestId

                    url = f"{self.services_url}/Ams/ServiceRequest/Close"
                    response = requests.post(url, data={"token": self.token, "data": json.dumps(params)})
                    data = json.loads(response.text)
                    if data["Status"] == 0:
                        logger.info(f"Service request {requestId} Cogsdale Status has then been closed.")
                else:
                    logger.info(f"Cogsdale order number {order_number} cannot be found in Cityworks.")
            return True
        except Exception as e:
            logger.error(e)
            return False


    def update_rescheduled_service_requests(self, order_info:list[{str, date}]) -> bool:
        try:
            order_numbers = [k for order in order_info for k in order.keys()]
            for order_number in order_numbers:
                url = f"{self.services_url}/Ams/ServiceRequest/Search"
                dict_search = {
                    "Text18": [order_number]
                    }
                response = requests.post(url, data={"token": self.token, "data": json.dumps(dict_search)})
                requestId = json.loads(response.text)["Value"]
                if len(requestId) > 0: # RequestID was found
                    logger.info(f"Cogsdale order number {order_number} has requestId {requestId[0]} in Cityworks.")
                    new_date = None
                    for order in order_info:
                        if order_number in order:
                            new_date = order[order_number].strftime("%Y-%m-%d")
                            break
                    logger.info(f"The service request {requestId} will be updated with the new scheduled date {new_date}.")    
                    custom_fields = self.get_custom_fields_from_request_id(requestId[0])
                    custom_field_values = {}
                    for field in custom_fields:
                        if field["CustFieldName"] == "Cogsdale Schedule Date":
                            custom_field_values[field["CustFieldId"]] = new_date
                            break

                    url = f"{self.services_url}/Ams/ServiceRequest/Update"
                    params = {
                    "RequestId": requestId[0],
                    "CustomFieldValues": custom_field_values
                    }
                    print(params)
                    response = requests.post(url, data={"token": self.token, "data": json.dumps(params)})
                    logger.info(f"Service request {requestId} Cogsdale Schedule Date has been updated to {new_date}.")
                else:
                    logger.info(f"The order number {order_number} cannot be found in Cityworks.")
                return True
        except Exception as e:
            logger.error(e)
            return False
if __name__ == "__main__":
    cfg = {
        "services_url": "https://citywksrv.ylwd.com/CityworksTest23/services",
        "username": "rshaw",
        "password": "Kiowa2022$"
    }        

    problem_mapping = {'BLUE TAG': 'WATER METER BLUE TAG', 'READ ONLY': 'WATER METER READ ONLY', 'SERVICE': 'SERVICE INVESTIGATE', 'RE-READ': 'WATER METER RE-READ', 'DELINQ SHUT OFF': 'WATER METER SHUT OFF FROM COLLECTIONS', 'VACANT WITH USE': 'WATER METER VACANT WITH USE', 'TURN ON': 'WATER METERS TURN ON', 'TURN OFF': 'WATER METERS TURN OFF', 'DAMAGED': 'DAMAGED', 'REMOVE CONST MT': 'CONSTRUCTION METER REMOVE', 'CONST TURN OFF': 'CONSTRUCTION METER TURN OFF', 'CONST TURN ON': 'CONSTRUCTION METER TURN ON', 'MOVE CONST MTR': 'CONSTRUCTION METER MOVE', 'METER TEST- EXT': 'METER TEST- EXT', 'REPLACE METER': 'REPLACE METER', 'OPS METER': 'OPS METER'}
    problem_descriptions = list(problem_mapping.values())
    print(problem_descriptions)
    cityworks = CityworksClient(cfg)
    # print(cityworks.token)
    custom_fields = cityworks.get_service_request_template_custom_fields(1082)
    print(custom_fields)
    problem_sids_to_sync = cityworks.get_problem_sid_from_problem_description(problem_descriptions)
    #print(problem_sids_to_sync)
    #tickets = cityworks.get_cogsdale_order_number_from_cityworks(problem_sids_to_sync)


    
