"""
Script Name: main.py
Description: Short description of what this script does.
Author: ZLU
Date: 10/5/2025
Python Version: 3.13.7+
"""

from pathlib import Path
import yaml, json
from dataclasses import asdict
import cityworks
from db import DBClient
from logger import Logger


logger = Logger.get_logger()

def load_yaml(file_path):
    """
        Loads a YAML file and returns the parsed data as a Python dictionary.
        Args:
            file_path (str | Path): Path to the YAML file.
        Returns:
            dict: Parsed YAML data.
    """
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"YAML file not found: {file_path}")

    with file_path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data



if __name__ == "__main__":
    workspace = Path(__file__).resolve().parent
    #workspace E:\arcgis\scripts\CustomAppsMSS\CogsdaleToCityworks
    print(f"The current working directory is {workspace}")

    logger.info("Script gets started ...")
    config_file = workspace / 'config' / 'config.yaml'
    logger.info(f"Reading configuration file from {config_file}...")
    config = load_yaml(config_file)
    
    # the mapping table of Cogdales problem to Cityworks problem
    problem_mapping = config["problem_code_map"]
    # print(problem_mapping)
    problem_descriptions = list(problem_mapping.values())

    # get the cogsdale order numbers based on the cogsdale problem codes <-> Cityworks problem codes
    cw = cityworks.CityworksClient(config["cityworks"])
    problem_sids_dict_to_sync = cw.get_problem_sid_from_problem_description(problem_descriptions)
    cogsdale_problem_cityworks_sid_mapping = {k: problem_sids_dict_to_sync[v] for k, v in problem_mapping.items() }

    cogsdale_order_numbers_in_cityworks = cw.get_cogsdale_order_number_from_cityworks(list(problem_sids_dict_to_sync.values()))
    # print(cogsdale_order_numbers_in_cityworks)

    db = DBClient(config["sqlserver"])

    pending_orders = db.fetch_pending_orders()
    if pending_orders:
        logger.info(f"Fetched {len(pending_orders)} orders from the database view.")
        print(f"Fetched {len(pending_orders)} orders")
        cityworks_pending_order = [po for po in pending_orders if po.request_type in problem_mapping.keys()]
        print(f"There are {len(cityworks_pending_order)} orders matching the problem types in Cityworks.")
        logger.info(f"There are {len(cityworks_pending_order)} orders matching the problem types in Cityworks.")
        # remove the pending order from the list if its order number is already in the Cityworks system
        cityworks_to_create_order = [po for po in cityworks_pending_order if po.order_number not in cogsdale_order_numbers_in_cityworks]
        logger.info(f"There are {len(cityworks_pending_order) - len(cityworks_to_create_order)} order(s) already in Cityworks.")
        if len(cityworks_to_create_order) > 0:
            logger.info(f"The {len(cityworks_to_create_order)} following Cogsdale order number will be created:")
            all_orders_dict_list = [asdict(po) for po in cityworks_to_create_order]
            logger.info("Pending orders to create:\n%s", json.dumps(all_orders_dict_list, indent=2, default=str))
            # creating service request in Cityworks, problem_mapping needs to be passed because we have to use the cogsdale problem to lookup the sid
            if cw.create_service_requests(all_orders_dict_list, cogsdale_problem_cityworks_sid_mapping):
                logger.info(f"The service requests have been created.\n")
        else:
            logger.info(f"No new service request need to be created.\n")

    #Checking status change from pending to cancelled
    canceled_orders = db.fetch_cancelled_orders()
    if len(canceled_orders) > 0:
        logger.info(f"There are {len(canceled_orders)} cancelled orders from Cogsdale since last run.")
        #Check if they are the right cityworks problem types and we only need the list of the order number
        canceled_orders_in_cityworks = [k for d in canceled_orders for k,v in d.items() if v in problem_mapping.keys()]
        if len(canceled_orders_in_cityworks) > 0:
            logger.info(f"There are {len(canceled_orders_in_cityworks)} service requests: {canceled_orders_in_cityworks} matching the problem types in Cityworks and need to be closed. ")
            if cw.close_service_requests(canceled_orders_in_cityworks):
                logger.info(f"All the canceled service requests have been processed.\n")
            else:
                logger.info(f"There is no canceled order matching the problem types in Cityworks.")
    else:
        logger.info(f"There is no canceled order from Cogsdale since last run.\n")
    #Checking rescheduled orders
    rescheduled_orders = db.fetch_rescheduled_orders()
    if len(rescheduled_orders) > 0:
        logger.info(f"There are {len(rescheduled_orders)} rescheduled orders from Cogsdale since last run.")
        #Check if they are the right cityworks problem types and we need the list of a dictionary of (order number: rescheduled date)
        rescheduled_orders_in_cityworks = [{k:v2} for k,v1,v2 in rescheduled_orders if v1 in problem_mapping.keys()]
        if len(rescheduled_orders_in_cityworks) > 0:
            logger.info(f"There are {len(rescheduled_orders_in_cityworks)} service requests matching the problem types in Cityworks and need to be updated with the new schedule.")
            if cw.update_rescheduled_service_requests(rescheduled_orders_in_cityworks):
                logger.info(f"All the rescheduled service requests have been processed.\n")
        else:
            logger.info(f"There is no rescheduled order matching the problem types in Cityworks.\n")
    else:
        logger.info(f"There is no rescheduled order from Cogsdale since last run.\n")    