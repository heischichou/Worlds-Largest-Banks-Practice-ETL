# Code for ETL operations on Country-GDP data

# Importing the required libraries
from bs4 import BeautifulSoup
import pandas as pd
import numpy as np
import sqlite3
from datetime import datetime
import requests

url = 'https://web.archive.org/web/20230908091635/https://en.wikipedia.org/wiki/List_of_largest_banks'
table_attribs=["Name", "MC_USD_Billion"]
db_name = 'Banks.db'
table_name = 'Largest_banks'
csv_path = './exchange_rate.csv'
output_path = './Largest_banks_data.csv'

def log_progress(message):
    ''' This function logs the mentioned message of a given stage of the
    code execution to a log file. Function returns nothing'''

    timestamp_format = '%Y-%h-%d-%H:%M:%S' # Year-Monthname-Day-Hour-Minute-Second 
    now = datetime.now() # get current timestamp 
    timestamp = now.strftime(timestamp_format) 
    with open("./code_log.txt","a") as f: 
        f.write(timestamp + ' : ' + message + '\n')

def extract(url, table_attribs):
    ''' This function aims to extract the required
    information from the website and save it to a data frame. The
    function returns the data frame for further processing. '''
    data = requests.get(url)
    soup = BeautifulSoup(data.text, "html.parser")
    table = soup.find("table", { "class": "wikitable"})
    tbody = table.find("tbody")

    df = pd.DataFrame(columns=table_attribs)

    if tbody is not None:
        rows = tbody.find_all("tr", class_=lambda c: c != "static-row-header")

        if rows is not None:
            for row in rows:
                cols = row.find_all("td")

                if (len(cols) > 0):
                    link = cols[1].find(lambda tag: tag.name == 'a' and tag.parent and tag.parent.name != 'span')\

                    if link is not None:
                        temp = pd.DataFrame({ "Name": link.text, "MC_USD_Billion": cols[2].get_text(strip=True) }, index=[0])

                        df = pd.concat([df, temp], ignore_index=True)

    print(df.head())

    return df

def transform(df, csv_path):
    ''' This function accesses the CSV file for exchange rate
	information, and adds three columns to the data frame, each
	containing the transformed version of Market Cap column to
	respective currencies'''

    df1 = pd.read_csv(csv_path)
    data_dict = df1.set_index('Currency').to_dict()['Rate']
    
    column_names = {
        "EUR": "MC_EUR_Billion",
        "GBP": "MC_GBP_Billion",
        "INR": "MC_INR_Billion"
    }

    for key, value in data_dict.items():
        df['MC_USD_Billion'] = df['MC_USD_Billion'].astype(float)
        df[column_names[key]] = df['MC_USD_Billion'] * float(value)
        df[column_names[key]] = df[column_names[key]].round(2)

    print(df['MC_EUR_Billion'][4], '\n', df.head())

    return df

def load_to_csv(df, output_path):
    ''' This function saves the final data frame as a CSV file in
	the provided path. Function returns nothing.'''

    df.to_csv(output_path)

def load_to_db(df, sql_connection, table_name):
    ''' This function saves the final data frame to a database
	table with the provided name. Function returns nothing.'''

    sql = df.to_sql(table_name, sql_connection, if_exists='replace', index=False)

def run_query(query_statement, sql_connection):
    ''' This function runs the query on the database table and
    prints the output on the terminal. Function returns nothing. '''

    print(query_statement)
    query_output = pd.read_sql(query_statement, sql_connection)
    print(query_output)

''' Here, you define the required entities and call the relevant
functions in the correct order to complete the project. Note that this
portion is not inside any function.'''

log_progress('Preliminaries complete. Initiating ETL process')

df = extract(url, table_attribs)

log_progress('Data extraction complete. Initiating Transformation process')

df = transform(df, csv_path)

log_progress('Data transformation complete. Initiating loading process')

load_to_csv(df, output_path)

log_progress('Data saved to CSV file')

sql_connection = sqlite3.connect(db_name)

log_progress('SQL Connection initiated.')

load_to_db(df, sql_connection, table_name)

log_progress('Data loaded to Database as table. Running the query')

query_statement = f"SELECT * from {table_name}"
run_query(query_statement, sql_connection)

log_progress('Process Complete.')

query_statement = f"SELECT AVG(MC_GBP_Billion) as market_capitalization from {table_name}"
run_query(query_statement, sql_connection)

log_progress('Process Complete.')

query_statement = f"SELECT Name from {table_name} LIMIT 5"
run_query(query_statement, sql_connection)

log_progress('Process Complete.')

sql_connection.close()

log_progress('Server Connection closed.')
