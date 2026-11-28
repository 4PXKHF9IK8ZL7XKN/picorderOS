#!/usr/bin/env python
import pika
import sys
import ast
import os
import base64
import statistics

from objects import *
from picosglobals import *
from datetime import timedelta
from datetime import datetime

keep_data_lengh = 900 # 15 min
keep_data_lengh_gps = 259200 # keep it 3 days 

import psycopg
from picos_psql_config import load_config

psql_connection = ""


if configure.rabbitmq_remote:
    credentials = pika.PlainCredentials(configure.rabbitmq_user,configure.rabbitmq_password)
    connection = pika.BlockingConnection(pika.ConnectionParameters(configure.rabbitmq_address,configure.rabbitmq_port,configure.rabbitmq_vhost,credentials))
    channel = connection.channel()
else:
    connection = pika.BlockingConnection(pika.ConnectionParameters('localhost'))
    channel = connection.channel()

channel.exchange_declare(exchange='sensor_data', exchange_type='topic')

result = channel.queue_declare('', exclusive=True)
queue_name = result.method.queue

channel.queue_bind(
    exchange='sensor_data', queue='', routing_key='bme680')
    
channel.queue_bind(
    exchange='sensor_data', queue='', routing_key='bmp280')
    
channel.queue_bind(
    exchange='sensor_data', queue='', routing_key='sht30')
 
channel.queue_bind(
    exchange='sensor_data', queue='', routing_key='scd4x')
    
channel.queue_bind(
    exchange='sensor_data', queue='', routing_key='lsm6ds3')

channel.queue_bind(
    exchange='sensor_data', queue='', routing_key='lis3mdl')

channel.queue_bind(
    exchange='sensor_data', queue='', routing_key='apds9960')
    
channel.queue_bind(
    exchange='sensor_data', queue='', routing_key='AS7331')

channel.queue_bind(
    exchange='sensor_data', queue='', routing_key='AS7341')

channel.queue_bind(
    exchange='sensor_data', queue='', routing_key='GPS_DATA')

channel.queue_bind(
    exchange='sensor_data', queue='', routing_key='sensehat')

channel.queue_bind(
    exchange='sensor_data', queue='', routing_key='thermal_frame')
  
channel.queue_bind(
    exchange='sensor_data', queue='', routing_key='thermal_frame_MLX90640') 
  
channel.queue_bind(
    exchange='sensor_data', queue='', routing_key='system_vitals')
   
channel.queue_bind(
    exchange='sensor_data', queue='', routing_key='generators')
    
channel.queue_bind(
    exchange='sensor_data', queue='', routing_key='wifi_stats')



def table_list():
    global config
    ret = []
    try:
        with psycopg.connect(**config) as conn:
            cur = conn.cursor()
            cur.execute("""SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'""")
            for table in cur.fetchall():
                table_unclean = str(table).strip("( ),")
                table_unclean = table_unclean[:-1]
                item = table_unclean[1:]
                ret.append(item)
            cur.close()
    except psycopg.Error as e:
        print(f"{type(e).__name__}: {e}")
        return False
    return ret


def table_exists(table_str):
    exists = False
    try:
        array_of_tables = table_list()
        if table_str in array_of_tables:
            exists = True
    except Exception as e:
        print(f"{type(e).__name__}: {e}")
        return False
    return exists

def table_create(table_str):
    global config
    ret = False
    try:
        with psycopg.connect(**config) as conn:
            cur = conn.cursor()
            cur.execute('CREATE TABLE "' + table_str + '" (id serial PRIMARY KEY, value real,timestamp numeric,latitude numeric,longitude numeric);')
            conn.commit()
            ret = table_exists(con, table_str)
            if ret is True:
                print("TABLE: ", table_str ,"CREATED")
            cur.close()
    except psycopg.Error as e:
        print(f"{type(e).__name__}: {e}")
        return False
    return ret  
    
def table_create_text(table_str):
    global config
    ret = False
    try:
        with psycopg.connect(**config) as conn:
            cur = conn.cursor()
            cur.execute('CREATE TABLE "' + table_str + '" (id serial PRIMARY KEY, value text,timestamp numeric,latitude numeric,longitude numeric);')
            cur.close()
            conn.commit()
        ret = table_exists(con, table_str)
        if ret is True:
            print("TABLE: ", table_str ,"CREATED")
    except psycopg.Error as e:
        print(f"{type(e).__name__}: {e}")
        return False
    return ret  
    
def table_create_gps(table_str):
    global config
    ret = False
    try:
        with psycopg.connect(**config) as conn:
            cur = conn.cursor()
            cur.execute('CREATE TABLE "' + table_str + '" (id serial PRIMARY KEY, speed real, altitude real, track real, sats real, timestamp numeric,latitude numeric ,longitude numeric);')
            cur.close()
            conn.commit()
        ret = table_exists(con, table_str)
        if ret is True:
            print("TABLE: ", table_str ,"CREATED")
    except psycopg.Error as e:
        print(f"{type(e).__name__}: {e}")
        return False
    return ret  
        
def table_create_termalframe_adv(table_str, lenght):
    global config
    construct = 'CREATE TABLE "' + table_str + '" (id serial PRIMARY KEY,'
    end = "timestamp numeric,latitude numeric ,longitude numeric);"
    for i in range(lenght):
        construct = construct + "val" + str(i) + " real, "
    construct = construct + end
    #print(construct)

    ret = False
    try:
        with psycopg.connect(**config) as conn:
            cur = conn.cursor()
            cur.execute(construct)
            cur.close()
            conn.commit()
        ret = table_exists(con, table_str)
        if ret is True:
            print("TABLE: ", table_str ,"CREATED")

    except psycopg.Error as e:
        print(f"{type(e).__name__}: {e}")
        return False
    return ret  
    

def table_drop(table_str):
    global config
    ret = False
    try:
        with psycopg.connect(**config) as conn:
            cur = conn.cursor()
            cur.execute('DROP TABLE "' + table_str + '" ;')
            cur.close()
            conn.commit()
        ret_check = table_exists(con, table_str)
        if ret_check is False:
            ret = True
            print("TABLE: ", table_str ,"DROPED")

    except psycopg.Error as e:
        print(f"{type(e).__name__}: {e}")
        return False
    return ret  

def get_table_col_names(table_str):
    global config

    col_names = []
    try:
        with psycopg.connect(**config) as conn:
            cur = conn.cursor()
            cur.execute('select * from "' + table_str + '" LIMIT 0')
            for desc in cur.description:
                col_names.append(desc[0])  
            cur.close()      

    except psycopg.Error as e:
        print(f"{type(e).__name__}: {e}")
        return False
    return col_names

def empty_tablecheck(table_str):
    global config
    ret = False
    try:
        with psycopg.connect(**config) as conn:
            cur = conn.cursor()
            cur.execute('select * from "' + table_str + '" LIMIT 0')
            lengh = len(cur.fetchall())
            cur.close()
    except psycopg.Error as e:
        if e == "no results to fetch":
            ret = True
    return ret
    
    
def return_lengh(table_str):
    global config
    ret = False
    try:
        with psycopg.connect(**config) as conn:
            cur = conn.cursor()
            cur.execute('select * from "' + table_str + '" ')
            lengh = len(cur.fetchall())
            ret = lengh
            cur.close()
    except psycopg.Error as e:
        print(f"{type(e).__name__}: {e}")
        return False
    return ret


def purge_data_totime(table_str_array, time_lengh_sec):
    global config
    # time is the lengh in the past from wehe the purge goes on to start , to keep the newest data
    ret = False
    for table_str in table_str_array:
        check_table = empty_tablecheck(table_str)
        now_time = time.time()
        time_past = now_time - time_lengh_sec 
        
        try:
            with psycopg.connect(**config) as conn:
                cur = conn.cursor()
                if check_table == False:
                    cur.execute('delete from "' + table_str + '" where timestamp < ' + str(time_past) + ' RETURNING *')
                    removed_items = len(cur.fetchall())
                    ret = removed_items
                    conn.commit()
                cur.close()

        except psycopg.Error as e:
            print(f"{type(e).__name__}: {e}")
            return False
        return ret
    
    
def insert_data(table_str_array, value_array, stamp, lat, lon, tag):
    global config
    print("Insert: ", table_str_array)
    for table_str in table_str_array:
        check_table = empty_tablecheck(table_str)
    ret = False
    
    try:
        with psycopg.connect(**config) as conn:
            cur = conn.cursor()
            for index,value in enumerate(value_array):
                query = f'INSERT INTO "{table_str_array[index]}" (value, timestamp, latitude, longitude) VALUES ( {value} ,  {stamp} , {lat} , {lon} ) RETURNING id,value, timestamp;'
                cur.execute(query)

                getback = cur.fetchall()
                if len(getback[0]) != 0:
                    # did unpacking the Tuple 
                    ret_id = int(str(getback[0][0]).strip('(, )'))
                    ret = True
                    print("good: ", getback)
            conn.commit()
            cur.close()


        return ret, ret_id

    except psycopg.Error as e:
        print(f"{type(e).__name__}: {e}")
        return False, None
    
    
def insert_data_gps(table_str, speed, altitude, track, sats, stamp, lat, lon, tag):
    global config
    #print("DEBUG:",table_str, speed, altitude, track, sats, stamp, lat, lon, tag)
    check_table = empty_tablecheck(con, table_str)
    ret = False
    try:
        with psycopg.connect(**config) as conn:
            cur = conn.cursor()
            cur.execute('INSERT INTO "' + table_str + '" (speed, altitude, track, sats, timestamp, latitude, longitude) VALUES ( '+ str(speed) + ' , ' + str(altitude) + ' , ' + str(track) + ' , ' + str(sats) + ' , ' +  str(stamp) + ' , ' + str(lat) + ' , ' + str(lon) + ') RETURNING id;')
            getback = cur.fetchall()
            conn.commit()
            if len(getback) != 0:
                # did unpacking the Tuple 
                ret_id = int(str(getback[0]).strip('(, )'))
                ret = True     
            cur.close()
    except psycopg.Error as e:
        print(f"{type(e).__name__}: {e}")
        return False
    return ret, ret_id 
 

def insert_data_termal_adv(table_str, array_var, lenght, stamp, lat, lon, tag):
    global config
    check_table = empty_tablecheck(con, table_str)
    ret = False
    ret_id = "Test"
    
    construct = 'INSERT INTO "' + table_str + '" ('
    mid = "timestamp, latitude, longitude) VALUES ("
    end = "'" + str(stamp) + "' , '" + str(lat) + "' , '" + str(lon) + "') RETURNING id;"
    for i in range(lenght):
        construct = construct + "val" + str(i) + ", "
    construct = construct + mid
    for i2 in range(lenght):
        construct = construct + "  " + str(array_var[i2]) + " ," 
    construct = construct + end
    
    #print(construct)
        
    try:
        with psycopg.connect(**config) as conn:
            cur = conn.cursor()
            cur.execute(construct)
            conn.commit()
            getback = cur.fetchall()
            if len(getback) != 0:
                # did unpacking the Tuple 
                ret_id = int(str(getback[0]).strip('(, )'))
                ret = True     
            cur.close()
    except psycopg.Error as e:
        print(f"{type(e).__name__}: {e}")
        return False
    return ret, ret_id      

    
def return_data_from_sql(table_str, time_lengh_sec, selection):
    global config
    ret = False
    now_time = time.time()
    time_past = now_time - time_lengh_sec 
    

    try:
        with psycopg.connect(**config) as conn:
            cur = conn.cursor()
            if selection == 0:
                cur.execute('select value from "' + table_str + '"  where timestamp > '+ str(time_past) + ' order by timestamp desc')
            elif selection == 1:
                cur.execute('select latitude from "' + table_str + '"  where timestamp > '+ str(time_past) + ' order by timestamp desc')
            elif selection == 2:
                cur.execute('select longitude from "' + table_str + '"  where timestamp > '+ str(time_past) + ' order by timestamp desc')

            values = cur.fetchall()
            ret = values
            cur.close()
    except psycopg.Error as e:
        if e == "no results to fetch":
            print( e )
    return ret       

def get_recent(tag, dsc, dev, time_ing, selection):    
    timelength = 0
    clean_slices = []
    slices = False

    table_string = '%s_%s_%s' % (tag,dsc,dev)
    table_data = return_data_from_sql(table_string, time_ing, selection)
    slices = table_data
    if type(table_data) != bool:
        timelength = len(table_data)
        for item in table_data:
            if selection == 0:
                item_clean = float(str(item).strip("(, )"))
            else:
                _,geo_str = str(item).strip("(, )").split("(")
                item_clean = float(geo_str.strip("'"))
            clean_slices.append(item_clean)
        slices = clean_slices
    return slices, timelength 
  
           
def callback(ch, method, properties, body):

    print(f" [x] {method.routing_key}:{body}")

    global GPS_DATA
    global BME680
    global SYSTEMVITALES
    global GENERATORS
    global SENSEHAT
    global TERMALFRAME
    global TERMALFRAME_MLX90640
    global selected_sensor_values
    global WIFI_STATS
    global psql_connection
    
    timestamp = time.time()
    fragdata = []
    fragdata_termal = []
    sensor_values = []
    trimmbuffer_flag = False
    trimmbuffer_flag_termal = False
            
    # configure buffersize
    if configure.buffer_size[0] == 0:
        targetsize = 128
    else:
        targetsize = configure.buffer_size[0]
        
     
    if method.routing_key == 'GPS_DATA':
        GPS_DATA[0], GPS_DATA[1], GPS_DATA[2], GPS_DATA[3], GPS_DATA[4], GPS_DATA[5], GPS_DATA[6], GPS_DATA[7], GPS_DATA[8], GPS_DATA[9], GPS_DATA[10], GPS_DATA[11], GPS_DATA[12], GPS_DATA[13], GPS_DATA[14], GPS_DATA[15], GPS_DATA[16], GPS_DATA[17], GPS_DATA[18], GPS_DATA[19], GPS_DATA[20] = body.decode().strip("[]").split(",")    
        # creates a new dataframe to add new data
        table_string = '%s_%s_%s' % (str(GPS_DATA[20]).strip("' "),'GPS_DATA','POS')
        ret = table_exists(table_string)
        if ret is False:
            table_create_gps( table_string)
        ret, ent_id = insert_data_gps( table_string, GPS_DATA[2], GPS_DATA[3], GPS_DATA[4], GPS_DATA[5], GPS_DATA[19], GPS_DATA[0], GPS_DATA[1], GPS_DATA[20])
        if ret is False:
            os.exit("SQL Write Faild")
        purge_data_totime( sensor_table_string_array, keep_data_lengh_gps)
         
    elif method.routing_key == 'bme680':    
        # decodes data byte stream and splits the values by comma
        sensor_values = body.decode().strip("()").split(",")
        origin_tag = sensor_values[-1:]
        del sensor_values[-1]        
        longitude = sensor_values[-1:]
        del sensor_values[-1]    
        latitude = sensor_values[-1:]
        del sensor_values[-1]
        sensortimestamp = sensor_values[-1:]
        del sensor_values[-1]
        index = 0
        sensor_value_array = []
        sensor_table_string_array = []
        for value in sensor_values:
            #print("BME680:", float(value))
            BME680[index][0] = float(value)
            sensor_value_array.append(BME680[index][0])                    
            BME680[index][6] = sensortimestamp[0]
            BME680[index][7] = latitude[0]
            BME680[index][8] = longitude[0]
            BME680[index][9] = origin_tag[0].strip("' '")
            #print("MATRIX", BME680[index])
            
            # creates a new dataframe to add new data
            table_string = '%s_%s_%s' % (BME680[index][9],BME680[index][5],BME680[index][3])
            sensor_table_string_array.append(table_string)

            ret = table_exists(table_string)
            if ret is False:
                table_create( table_string)
            
            index = index + 1    
                    
        ret, ent_id = insert_data( sensor_table_string_array, sensor_value_array , BME680[1][6], BME680[1][7], BME680[1][8],BME680[1][9])
        if ret is False:
            os.exit("SQL Write Faild")
        
        purge_data_totime( sensor_table_string_array, keep_data_lengh)


    elif method.routing_key == 'system_vitals':
        sensor_array_unclean = []
        sensor_values = [0,1,2,3,4,5,6,7]
        #decodes data byte stream and splits the values by comma
        sensor_array_unclean = body.decode().strip("()").split(",")        
        
        origin_tag = sensor_array_unclean[-1:]
        del sensor_array_unclean[-1]                
        longitude = sensor_array_unclean[-1:]
        del sensor_array_unclean[-1]                    
        latitude = sensor_array_unclean[-1:]
        del sensor_array_unclean[-1]
        sensortimestamp = sensor_array_unclean[-1:]
        del sensor_array_unclean[-1]
        cleanup_index = 0
        for value4555 in sensor_array_unclean:
            if cleanup_index == 0:
                # uptime
                sensor_values[0] = value4555.strip("'")
            elif cleanup_index == 1:
                # CPU Load Overall last min
                sensor_values[1] = float(value4555.strip('( '))
                cpu_percalc = (sensor_values[1]*100)
                sensor_values[3] = float(cpu_percalc)
            elif cleanup_index == 5:
                # CPU Temperatur
                array2541 = value4555.rsplit('=')
                sensor_values[2] = float(array2541[1])
            elif cleanup_index == 13:
                # virtual mem
                array2541 = value4555.rsplit('=')
                sensor_values[4] = float(array2541[1].strip(' )'))
            elif cleanup_index == 17:
                # diskussage in percentage i skipped bytes
                array56461 = value4555.rsplit('=')            
                sensor_values[5] = float(array56461[1].strip(' )'))
            elif cleanup_index == 18:
                # bytes send bytes
                sensor_values[6] = float(value4555)
            elif cleanup_index == 19:
                # bytes rec 
                sensor_values[7] = float(value4555)
            cleanup_index = cleanup_index + 1

        index = 0
        sensor_value_array = []
        sensor_table_string_array = []
        for value in sensor_values:
            #print("SYSTEMVITALES:", value)
            SYSTEMVITALES[index][0] = float(value)
            sensor_value_array.append(SYSTEMVITALES[index][0])                        
            SYSTEMVITALES[index][6] = sensortimestamp[0]
            SYSTEMVITALES[index][7] = latitude[0]
            SYSTEMVITALES[index][8] = longitude[0]
            SYSTEMVITALES[index][9] = origin_tag[0].strip("' '")
            #print("MATRIX", SYSTEMVITALES[index])
            
            # creates a new dataframe to add new data
            table_string = '%s_%s_%s' % (SYSTEMVITALES[index][9],SYSTEMVITALES[index][5],SYSTEMVITALES[index][3])
            sensor_table_string_array.append(table_string)

            ret = table_exists(table_string)
            if ret is False:
                table_create( table_string)
            
            index = index + 1    
        ret, ent_id = insert_data( sensor_table_string_array, sensor_value_array, SYSTEMVITALES[1][6], SYSTEMVITALES[1][7], SYSTEMVITALES[1][8], SYSTEMVITALES[1][9])
        if ret is False:
            os.exit("SQL Write Faild")
        
        purge_data_totime( sensor_table_string_array, keep_data_lengh)       
            

    
             
    elif method.routing_key == 'generators':
        # decodes data byte stream and splits the values by comma
        sensor_values = body.decode().strip("()").split(",")
        origin_tag = sensor_values[-1:]
        del sensor_values[-1]        
        longitude = sensor_values[-1:]
        del sensor_values[-1]    
        latitude = sensor_values[-1:]
        del sensor_values[-1]
        sensortimestamp = sensor_values[-1:]
        del sensor_values[-1]    
        index = 0
        sensor_value_array = []
        sensor_table_string_array = []
        for value in sensor_values:
            #print("GENERATORS:", float(value))
            GENERATORS[index][0] = float(value)  
            sensor_value_array.append(GENERATORS[index][0])                     
            GENERATORS[index][6] = sensortimestamp[0]
            GENERATORS[index][7] = latitude[0]
            GENERATORS[index][8] = longitude[0]
            GENERATORS[index][9] = origin_tag[0].strip("' '")
            #print("MATRIX", GENERATORS[index])
        
            # creates a new dataframe to add new data
            table_string = '%s_%s_%s' % (GENERATORS[index][9],GENERATORS[index][5],GENERATORS[index][3])
            sensor_table_string_array.append(table_string)

            ret = table_exists(table_string)
            if ret is False:
                table_create( table_string)
            
            index = index + 1
            
        ret, ent_id = insert_data( sensor_table_string_array,sensor_value_array, GENERATORS[1][6], GENERATORS[1][7], GENERATORS[1][8],GENERATORS[1][9])
        if ret is False:
            os.exit("SQL Write Faild")
        
        purge_data_totime( sensor_table_string_array, keep_data_lengh)
                        
                
    
                 
    elif method.routing_key == 'sensehat':
        # decodes data byte stream and splits the values by comma
        sensor_values = body.decode().strip("()").split(",")
        origin_tag = sensor_values[-1:]
        del sensor_values[-1]        
        longitude = sensor_values[-1:]
        del sensor_values[-1]    
        latitude = sensor_values[-1:]
        del sensor_values[-1]
        sensortimestamp = sensor_values[-1:]
        del sensor_values[-1]    
        index = 0
        sensor_value_array = []
        sensor_table_string_array = []
        for value in sensor_values:
            #print("SENSEHAT:", float(value))
            SENSEHAT[index][0] = float(value)  
            sensor_value_array.append(SENSEHAT[index][0])                     
            SENSEHAT[index][6] = sensortimestamp[0]
            SENSEHAT[index][7] = latitude[0]
            SENSEHAT[index][8] = longitude[0]
            SENSEHAT[index][9] = origin_tag[0].strip("' '")
            #print("MATRIX", SENSEHAT[index])

            # creates a new dataframe to add new data
            table_string = '%s_%s_%s' % (SENSEHAT[index][9],SENSEHAT[index][5],SENSEHAT[index][3])
            sensor_table_string_array.append(table_string)

            ret = table_exists(table_string)
            if ret is False:
                table_create( table_string)
             
            index = index + 1
            
        ret, ent_id = insert_data( sensor_table_string_array,sensor_value_array, SENSEHAT[1][6], SENSEHAT[1][7], SENSEHAT[1][8],SENSEHAT[1][9])
        if ret is False:
            os.exit("SQL Write Faild")
        
        purge_data_totime( sensor_table_string_array, keep_data_lengh)        
                
            
    
             
    elif method.routing_key == 'apds9960':
        # decodes data byte stream and splits the values by comma
        sensor_values = body.decode().strip(" () ").split(",")    
        origin_tag = sensor_values[-1:]
        del sensor_values[-1]        
        longitude = sensor_values[-1:]
        del sensor_values[-1]    
        latitude = sensor_values[-1:]
        del sensor_values[-1]
        sensortimestamp = sensor_values[-1:]
        del sensor_values[-1]            
        index = 0  
        sensor_value_array = []
        sensor_table_string_array = []  
        for value in sensor_values:
            #print("APDS9960:", float(value))
            APDS9960[index][0] = int(value)     
            sensor_value_array.append(APDS9960[index][0])                    
            APDS9960[index][6] = sensortimestamp[0]
            APDS9960[index][7] = latitude[0]
            APDS9960[index][8] = longitude[0]
            APDS9960[index][9] = origin_tag[0].strip("' '")
            #print("MATRIX", APDS9960[index])
                
            # creates a new dataframe to add new data
            table_string = '%s_%s_%s' % (APDS9960[index][9],APDS9960[index][5],APDS9960[index][3])
            sensor_table_string_array.append(table_string)

            ret = table_exists(table_string)
            if ret is False:
                table_create( table_string)
                
            index = index + 1
            
        ret, ent_id = insert_data( sensor_table_string_array,sensor_value_array, APDS9960[1][6], APDS9960[1][7], APDS9960[1][8],APDS9960[1][9])
        if ret is False:
            os.exit("SQL Write Faild")
        
        purge_data_totime( sensor_table_string_array, keep_data_lengh)            
            
            
        
    
             
    elif method.routing_key == 'lis3mdl':
        # decodes data byte stream and splits the values by comma
        sensor_values = body.decode().strip("()").split(",")    
        origin_tag = sensor_values[-1:]
        del sensor_values[-1]        
        longitude = sensor_values[-1:]
        del sensor_values[-1]    
        latitude = sensor_values[-1:]
        del sensor_values[-1]
        sensortimestamp = sensor_values[-1:]
        del sensor_values[-1]        
        index = 0
        sensor_value_array = []
        sensor_table_string_array = []            
        for value in sensor_values:
            #print("LIS3MDL:", float(value))
            LIS3MDL[index][0] = float(value)   
            sensor_value_array.append(LIS3MDL[index][0])                      
            LIS3MDL[index][6] = sensortimestamp[0]
            LIS3MDL[index][7] = latitude[0]
            LIS3MDL[index][8] = longitude[0]
            LIS3MDL[index][9] = origin_tag[0].strip("' '")
            #print("MATRIX", LIS3MDL[index])

            # creates a new dataframe to add new data
            table_string = '%s_%s_%s' % (LIS3MDL[index][9],LIS3MDL[index][5],LIS3MDL[index][3])
            sensor_table_string_array.append(table_string)

            ret = table_exists(table_string)
            if ret is False:
                table_create( table_string)
                
            index = index + 1
            
        ret, ent_id = insert_data( sensor_table_string_array,sensor_value_array, LIS3MDL[1][6], LIS3MDL[1][7], LIS3MDL[1][8],LIS3MDL[1][9])
        if ret is False:
            os.exit("SQL Write Faild")
        
        purge_data_totime( sensor_table_string_array, keep_data_lengh)
                     

     
    elif method.routing_key == 'lsm6ds3':
        # decodes data byte stream and splits the values by comma
        sensor_values = body.decode().strip("()").split(",")
        origin_tag = sensor_values[-1:]
        del sensor_values[-1]        
        longitude = sensor_values[-1:]
        del sensor_values[-1]    
        latitude = sensor_values[-1:]
        del sensor_values[-1]
        sensortimestamp = sensor_values[-1:]
        del sensor_values[-1]            
        index = 0 
        sensor_value_array = []
        sensor_table_string_array = []   
        for value in sensor_values:
            #print("LSM6DS3:", float(value))
            LSM6DS3[index][0] = float(value)  
            sensor_value_array.append(LSM6DS3[index][0])                             
            LSM6DS3[index][6] = sensortimestamp[0]
            LSM6DS3[index][7] = latitude[0]
            LSM6DS3[index][8] = longitude[0]
            LSM6DS3[index][9] = origin_tag[0].strip("' '")
            #print("MATRIX", LSM6DS3[index])

            # creates a new dataframe to add new data
            table_string = '%s_%s_%s' % (LSM6DS3[index][9],LSM6DS3[index][5],LSM6DS3[index][3])
            sensor_table_string_array.append(table_string)

            ret = table_exists(table_string)
            if ret is False:
                table_create( table_string)
                
            index = index + 1
            
        ret, ent_id = insert_data( sensor_table_string_array,sensor_value_array, LSM6DS3[1][6], LSM6DS3[1][7], LSM6DS3[1][8],LSM6DS3[1][9])
        if ret is False:
            os.exit("SQL Write Faild")
        
        purge_data_totime( sensor_table_string_array, keep_data_lengh)
            
                
        
     
    elif method.routing_key == 'scd4x':
        # decodes data byte stream and splits the values by comma
        sensor_values = body.decode().strip("()").split(",")
        origin_tag = sensor_values[-1:]
        del sensor_values[-1]        
        longitude = sensor_values[-1:]
        del sensor_values[-1]    
        latitude = sensor_values[-1:]
        del sensor_values[-1]
        sensortimestamp = sensor_values[-1:]
        del sensor_values[-1]    
        index = 0
        sensor_value_array = []
        sensor_table_string_array = []
        for value in sensor_values:
            #print("SCD4X:", float(value))
            SCD4X[index][0] = float(value)  
            sensor_value_array.append(SCD4X[index][0])                      
            SCD4X[index][6] = sensortimestamp[0]
            SCD4X[index][7] = latitude[0]
            SCD4X[index][8] = longitude[0]
            SCD4X[index][9] = origin_tag[0].strip("' '")
            #print("MATRIX", SCD4X[index])

            # creates a new dataframe to add new data
            table_string = '%s_%s_%s' % (SCD4X[index][9],SCD4X[index][5],SCD4X[index][3])
            sensor_table_string_array.append(table_string)

            ret = table_exists(table_string)
            if ret is False:
                table_create( table_string)
                
                
            index = index + 1
            
        ret, ent_id = insert_data( sensor_table_string_array,sensor_value_array, SCD4X[1][6], SCD4X[1][7], SCD4X[1][8],SCD4X[1][9])
        if ret is False:
            os.exit("SQL Write Faild")
        
        purge_data_totime( sensor_table_string_array, keep_data_lengh)
            
       
        
     
    elif method.routing_key == 'sht30':
        # decodes data byte stream and splits the values by comma
        sensor_values = body.decode().strip("()").split(",")
        origin_tag = sensor_values[-1:]
        del sensor_values[-1]        
        longitude = sensor_values[-1:]
        del sensor_values[-1]    
        latitude = sensor_values[-1:]
        del sensor_values[-1]
        sensortimestamp = sensor_values[-1:]
        del sensor_values[-1]        
        index = 0     
        sensor_value_array = []
        sensor_table_string_array = []   
        for value in sensor_values:
            #print("SHT30:", float(value))
            SHT30[index][0] = float(value)    
            sensor_value_array.append( SHT30[index][0])                  
            SHT30[index][6] = sensortimestamp[0]
            SHT30[index][7] = latitude[0]
            SHT30[index][8] = longitude[0]
            SHT30[index][9] = origin_tag[0].strip("' '")
            #print("SHT30", SHT30[index])        

            # creates a new dataframe to add new data
            table_string = '%s_%s_%s' % (SHT30[index][9],SHT30[index][5],SHT30[index][3])
            sensor_table_string_array.append(table_string)

            ret = table_exists(table_string)
            if ret is False:
                table_create( table_string)
                
                
            index = index + 1
            
        ret, ent_id = insert_data( sensor_table_string_array,sensor_value_array, SHT30[1][6], SHT30[1][7], SHT30[1][8],SHT30[1][9])
        if ret is False:
            os.exit("SQL Write Faild")
        
        purge_data_totime( sensor_table_string_array, keep_data_lengh)

    
     
    elif method.routing_key == 'bmp280':
        # decodes data byte stream and splits the values by comma
        sensor_values = body.decode().strip("()").split(",")    
        origin_tag = sensor_values[-1:]
        del sensor_values[-1]        
        longitude = sensor_values[-1:]
        del sensor_values[-1]    
        latitude = sensor_values[-1:]
        del sensor_values[-1]
        sensortimestamp = sensor_values[-1:]
        del sensor_values[-1]        
        index = 0   
        sensor_value_array = []
        sensor_table_string_array = [] 
        for value in sensor_values:
            #print("BMP280:", float(value))
            BMP280[index][0] = float(value)  
            sensor_value_array.append(BMP280[index][0])                      
            BMP280[index][6] = sensortimestamp[0]
            BMP280[index][7] = latitude[0]
            BMP280[index][8] = longitude[0]
            BMP280[index][9] = origin_tag[0].strip("' '")
            #print("MATRIX", BMP280[index])

            # creates a new dataframe to add new data
            table_string = '%s_%s_%s' % (BMP280[index][9],BMP280[index][5],BMP280[index][3])
            sensor_table_string_array.append(table_string)

            ret = table_exists(table_string)
            if ret is False:
                table_create( table_string)
                
            index = index + 1
            
        ret, ent_id = insert_data( sensor_table_string_array,sensor_value_array, BMP280[1][6], BMP280[1][7], BMP280[1][8],BMP280[1][9])
        if ret is False:
            os.exit("SQL Write Faild")
        
        purge_data_totime( sensor_table_string_array, keep_data_lengh)

            
    elif method.routing_key == 'AS7331':
        # decodes data byte stream and splits the values by comma
        sensor_values = body.decode().strip("()").split(",")    
        origin_tag = sensor_values[-1:]
        del sensor_values[-1]        
        longitude = sensor_values[-1:]
        del sensor_values[-1]    
        latitude = sensor_values[-1:]
        del sensor_values[-1]
        sensortimestamp = sensor_values[-1:]
        del sensor_values[-1]        
        index = 0
        sensor_value_array = []
        sensor_table_string_array = []
        #print(sensor_values)
        for value in sensor_values:
            #print("AS7331:", float(value))
            AS7331[index][0] = float(value)
            sensor_value_array.append(AS7331[index][0])                      
            AS7331[index][6] = sensortimestamp[0]
            AS7331[index][7] = latitude[0]
            AS7331[index][8] = longitude[0]
            AS7331[index][9] = origin_tag[0].strip("' '")
            #print("MATRIX", AS7331[index])

            # creates a new dataframe to add new data
            table_string = '%s_%s_%s' % (AS7331[index][9],AS7331[index][5],AS7331[index][3])
            sensor_table_string_array.append(table_string)

            ret = table_exists(table_string)
            if ret is False:
                table_create( table_string)
                
            index = index + 1
            
        ret, ent_id = insert_data( sensor_table_string_array,sensor_value_array, AS7331[1][6], AS7331[1][7], AS7331[1][8],AS7331[1][9])
        if ret is False:
            os.exit("SQL Write Faild")
        
        purge_data_totime( sensor_table_string_array, keep_data_lengh)
            
            
            
    elif method.routing_key == 'AS7341':
        # decodes data byte stream and splits the values by comma
        sensor_values = body.decode().strip("()").split(",")    
        origin_tag = sensor_values[-1:]
        del sensor_values[-1]        
        longitude = sensor_values[-1:]
        del sensor_values[-1]    
        latitude = sensor_values[-1:]
        del sensor_values[-1]
        sensortimestamp = sensor_values[-1:]
        del sensor_values[-1]        
        index = 0
        sensor_value_array = []
        sensor_table_string_array = []
        #print(sensor_values)
        for value in sensor_values:
            #print("AS7341:", float(value))
            AS7341[index][0] = float(value) 
            sensor_value_array.append(AS7341[index][0])                      
            AS7341[index][6] = sensortimestamp[0]
            AS7341[index][7] = latitude[0]
            AS7341[index][8] = longitude[0]
            AS7341[index][9] = origin_tag[0].strip("' '")
            #print("MATRIX", AS7341[index])

            # creates a new dataframe to add new data
            table_string = '%s_%s_%s' % (AS7341[index][9],AS7341[index][5],AS7341[index][3])
            sensor_table_string_array.append(table_string)

            ret = table_exists(table_string)
            if ret is False:
                table_create( table_string)
                
            index = index + 1
            
        ret, ent_id = insert_data( sensor_table_string_array,sensor_value_array, AS7341[1][6], AS7341[1][7], AS7341[1][8],AS7341[1][9])
        if ret is False:
            os.exit("SQL Write Faild")
        
        purge_data_totime( sensor_table_string_array, keep_data_lengh)
            

            
            
    
     
    elif method.routing_key == 'thermal_frame':
        # decodes data byte stream and splits the values by comma
        sensor_values = body.decode()
        sensor_frame = ast.literal_eval(sensor_values)            
        
        origin_tag = sensor_frame[4]
        longitude = sensor_frame[3]
        latitude = sensor_frame[2]
        sensortimestamp = sensor_frame[1]

        index = 0  
        sensor_value_array = []
        sensor_table_string_array = []      
        for sensor_array_line in sensor_frame[0]:
            for datapoint in sensor_array_line:
                TERMALFRAME[index] = float(datapoint)
                index = index + 1
    
        #print("MATRIX", TERMALFRAME)
        
        # creates a new dataframe to add new data
        table_string = '%s_%s_%s' % (origin_tag,'TERMALFRAME','ARRAY')
        sensor_table_string_array.append(table_string)
        
        #table_drop(table_string)

        ret = table_exists(table_string)
        if ret is False:
            table_create_termalframe_adv( table_string, 64)
            
            
        index = index + 1

            
        ret, ent_id = insert_data_termal_adv( table_string, TERMALFRAME, 64, sensortimestamp, latitude, longitude,  origin_tag )
        #print("Termal",ret, ent_id)
        if ret is False:
            os.exit("SQL Write Faild")
            
        purge_data_totime( table_string, keep_data_lengh)
        
        
        
    elif method.routing_key == 'thermal_frame_MLX90640':
        # decodes data byte stream and splits the values by comma
        sensor_values = body.decode()
        sensor_frame = ast.literal_eval(sensor_values)            
                
        origin_tag = sensor_frame[4]
        longitude = sensor_frame[3]
        latitude = sensor_frame[2]
        sensortimestamp = sensor_frame[1]

        index = 0        
        for datapoint in sensor_frame[0]:
            #print(index)
            TERMALFRAME_MLX90640[index] = float(datapoint)
            index = index + 1
    
        #print("MATRIX", TERMALFRAME_MLX90640)
        
        # creates a new dataframe to add new data
        table_string = '%s_%s_%s' % (origin_tag,'TERMALFRAME_MLX90640','ARRAY')
        
        #table_drop(table_string)

        ret = table_exists(table_string)
        if ret is False:
            table_create_termalframe_adv( table_string, 768)

            
        ret, ent_id = insert_data_termal_adv( table_string, TERMALFRAME_MLX90640, 768, sensortimestamp, latitude, longitude,  origin_tag )
        #print("Termal_MLX90640",ret, ent_id)
        if ret is False:
            os.exit("SQL Write Faild")
            
        purge_data_totime( table_string, keep_data_lengh)
        
        
    elif method.routing_key == 'wifi_stats':
        # decodes data byte stream and splits the values by comma
        sensor_values_raw = body.decode().lstrip("(").rstrip(")")
        sensor_values_array = sensor_values_raw.split(",")
        
        origin_tag = sensor_values_array[-1:]
        del sensor_values_array[-1]    
        sensor_values_raw = sensor_values_raw.rstrip(origin_tag[0])
        sensor_values_raw = sensor_values_raw.rstrip(",")
        
        longitude = sensor_values_array[-1:]
        del sensor_values_array[-1]    
        sensor_values_raw = sensor_values_raw.rstrip(longitude[0])
        sensor_values_raw = sensor_values_raw.rstrip(",")
        
        latitude = sensor_values_array[-1:]
        del sensor_values_array[-1]
        sensor_values_raw = sensor_values_raw.rstrip(latitude[0])
        sensor_values_raw = sensor_values_raw.rstrip(",")        
        
        sensortimestamp = sensor_values_array[-1:]
        del sensor_values_array[-1]        
        sensor_values_raw = sensor_values_raw.rstrip(sensortimestamp[0])
        sensor_values_raw = sensor_values_raw.rstrip(",")    
                
        index = 0    
        #print("WIFI_STATS:", str(value))
        WIFI_STATS[index][0] = str(sensor_values_raw)                    
        WIFI_STATS[index][6] = sensortimestamp[0]
        WIFI_STATS[index][7] = latitude[0]
        WIFI_STATS[index][8] = longitude[0]
        WIFI_STATS[index][9] = origin_tag[0].strip("' '")
        #print("MATRIX", WIFI_STATS[index])

        # creates a new dataframe to add new data
        table_string = '%s_%s_%s' % (WIFI_STATS[index][9],WIFI_STATS[index][5],WIFI_STATS[index][3])
        
        #print(table_string)

        ret = table_exists(table_string)
        if ret is False:
            table_create_text( table_string)
        
        prepare_byte_object = '%s' % base64.b64encode(WIFI_STATS[index][0].encode('utf8'))
        ret, ent_id = insert_data(table_string, prepare_byte_object[1:], WIFI_STATS[index][6], WIFI_STATS[index][7], WIFI_STATS[index][8],WIFI_STATS[index][9])
        if ret is False:
            os.exit("SQL Write Faild")
        
        purge_data_totime( table_string, keep_data_lengh)
                
    return

# reading the last 10 minutes from the database and avg the values for the 10min Table
def save_dwd_10_avg(tag, dsc, dev):       
    # getting the sensor values
    recent, elements_forgieventime = get_recent(tag, dsc, dev, 600,0)
    if type(recent) != bool and len(recent) != 0: 
        sensor_avr_value = statistics.mean(recent)   
    else:
        print("No Data Returnd")
        
    # getting the latitude values
    recent, elements_forgieventime = get_recent(tag, dsc, dev, 600,1)
    if type(recent) != bool and len(recent) != 0: 
        sensor_avr_latitude = statistics.mean(recent) 
    else:
        print("No Data Returnd")
        
    # getting the longitude values
    recent, elements_forgieventime = get_recent(tag, dsc, dev, 600,2)
    if type(recent) != bool and len(recent) != 0: 
        sensor_avr_longitude = statistics.mean(recent) 
    else:
        print("No Data Returnd")
        
        
    table_string = '%s_%s_%s10m' % (tag,dsc,dev)   
        
    ret = table_exists(table_string)
    if ret is False:
        table_create_text( table_string)
    
    ret, ent_id = insert_data(table_string, [float(sensor_avr_value)], time.time(), sensor_avr_latitude, sensor_avr_longitude,tag)
    if ret is False:
        os.exit("SQL Write Faild")

    purge_data_totime( table_string, keep_data_lengh_gps)


# I want to emulate a messurment from the DWD with messurment on every 10 minutes. 
def check_time():    
    now = datetime.now().minute
    if now == 00 or now == 10 or now == 20 or now == 30 or now == 40 or now == 50:
        #print(datetime.now())
        save_dwd_10_avg("local","BME680","Barometer")
        save_dwd_10_avg("local","BME680","Thermometer")
        save_dwd_10_avg("local","BME680","Hygrometer")
        save_dwd_10_avg("local","BME680","ALT")
        save_dwd_10_avg("local","BME680","VOC")

class Job(threading.Thread):
    def __init__(self, interval, execute, *args, **kwargs):
        threading.Thread.__init__(self)
        self.daemon = False
        self.stopped = threading.Event()
        self.interval = interval
        self.execute = execute
        self.args = args
        self.kwargs = kwargs

    def stop(self):
                self.stopped.set()
                self.join()
    def run(self):
            while not self.stopped.wait(self.interval.total_seconds()):
                self.execute(*self.args, **self.kwargs)        
    
# Prepare connection to PSQL
config = load_config()

if __name__ == "__main__":
    channel.basic_consume(queue='',on_message_callback=callback, auto_ack=True)
    
    cron_job = Job(interval=timedelta(seconds=60), execute=check_time)

    try:    
        cron_job.start()
        channel.start_consuming()
    except (KeyboardInterrupt or Exception or OSError) as e:
        print("Termination", e)
        sys.exit(1)






