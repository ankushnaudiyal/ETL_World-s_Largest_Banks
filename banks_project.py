import pandas as pd 
import numpy as np 
from datetime import datetime
import sqlite3 as  sql
import requests
from bs4 import BeautifulSoup as bs

url = 'https://web.archive.org/web/20230908091635/https://en.wikipedia.org/wiki/List_of_largest_banks'
exchange_rate_csv = './exchange_rate.csv'
table_attribs = ['Name', 'MC_USD_Billion']
output_csv = './Largest_banks_data.csv'
table_name = 'Largest_banks'
log_file = './code_log.txt'

def extract(url, attributes):
    page = requests.get(url).text
    data = bs(page, 'html.parser')
    df = pd.DataFrame(columns=attributes)
    tables = data.find_all('tbody')
    rows = tables[0].find_all("tr")
    for row in rows:
        cols = row.find_all('td')
        if len(cols)!=0:
            data_dict = {
                "Name": cols[1].get_text(strip=True),
                "MC_USD_Billion":float(cols[2].get_text().replace("\n", "").strip())
            }
            df1 = pd.DataFrame(data_dict, index=[0])
            df = pd.concat([df,df1], ignore_index=True)
    return df

def transform(df):
    exchange_rate_df = pd.read_csv(exchange_rate_csv)
    dict = exchange_rate_df.set_index('Currency').to_dict()['Rate']
    gbp_rate = float(dict['GBP'])
    eur_rate = float(dict['EUR'])
    inr_rate = float(dict['INR'])
    df['MC_GBP_Billion'] = [np.round(x*gbp_rate,2) for x in df['MC_USD_Billion']]
    df['MC_EUR_Billion'] = [np.round(x*eur_rate,2) for x in df['MC_USD_Billion']]
    df['MC_INR_Billion'] = [np.round(x*inr_rate,2) for x in df['MC_USD_Billion']]
    return df


def load_to_csv(df, output_csv):
    df.to_csv(output_csv, index=False)

def load_to_db(df, sql_connection, table_name):
    df.to_sql(table_name, sql_connection, if_exists='replace', index=False)

def run_query(query_statement, sql_connection):
    print(query_statement)
    query_output = pd.read_sql(query_statement, sql_connection)
    print(query_output)

def log_progress(message):
    timestamp_format = '%Y-%h-%d-%H:%M:%S' # Year-Monthname-Day-Hour-Minute-Second 
    now = datetime.now() # get current timestamp 
    timestamp = now.strftime(timestamp_format) 
    with open("./code_log.txt","a") as f: 
        f.write(timestamp + ' : ' + message + '\n')


log_progress('Preliminaries complete. Initiating ETL process')

extract_df = extract(url, table_attribs)
log_progress('Data extraction complete. Initiating Transformation process')

transform_df = transform(extract_df)
log_progress('Data transformation complete. Initiating Loading process')

load_to_csv(transform_df, output_csv)
log_progress('Data saved to CSV file')

sql_connection = sql.connect("Banks.db")
log_progress('SQL Connection initiated')

load_to_db(transform_df,sql_connection,table_name)
log_progress('Data loaded to Database as a table, Executing queries')

query_statement = f'SELECT * from {table_name}'
run_query(query_statement, sql_connection)

query_statement = f'SELECT AVG(MC_GBP_Billion) FROM {table_name}'
run_query(query_statement, sql_connection)

query_statement = f'SELECT Name FROM {table_name} LIMIT 5'
run_query(query_statement, sql_connection)

log_progress('Process Complete')

sql_connection.close()


