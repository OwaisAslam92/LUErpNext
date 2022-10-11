# -*- coding: utf-8 -*-
# Copyright (c) 2021, CCC and contributors
# For license information, please see license.txt


from __future__ import unicode_literals
from frappe import _
import frappe
from frappe.utils.file_manager import upload
from frappe.model.document import Document
from frappe.utils.background_jobs import enqueue
from datetime import datetime
# from datetime import timedelta

from datetime import datetime, date, timedelta
from datetime import *
import calendar


from frappe import utils
from frappe.defaults import get_user_permissions
from frappe.utils import add_days, getdate, formatdate, nowdate ,  get_first_day, date_diff, add_years  , flt, cint, getdate, now
from json import loads
from frappe.utils.file_manager import upload
from frappe.utils import cint
import logging
from lxml import html
import json
import arrow
from bs4 import BeautifulSoup
import numpy as np
import ast




class EmployeeCheckin(Document):
#custom method Validateion data

	def validate(self):
		self.attendance_date = self.time.split(" ")[0]
		validate_date = self.validate_attendance_date()
		if validate_date.get("result") == False:
			res["message"] = validate_date.get("message")
		else:
			validate_today = self.valiate_today_attendance()
			result = validate_today.get("result")
			if result == 1:
				# frappe.msgprint("submitted")
				d = validate_today.get("data").get("name")
				if d:
					self.update_after_submitted(d, self.log_type)
			elif result == 2:
				# frappe.msgprint("cancelled")
				print("")
			elif result == 0:
				# frappe.msgprint("Already Created Need to udpate. ")
				d = validate_today.get("data").get("name")
				if d:
					self.update_attendance(d)
			elif result == 3:
				# frappe.msgprint(" New Created")
				self.create_new_attendance()
			else:
				# frappe.msgprint(" New Created")
				self.create_new_attendance()

#custom method check duplicate log


	def validate_duplicate_log(self):
		res = {
			"message" :  "",
			"result" : False
		}
		doc = frappe.db.exists('Employee Checkin', {
			'employee': self.employee,
			'time': self.time,
			'name': ['!=', self.name]})
		if doc:
			doc_link = frappe.get_desk_link('Employee Checkin', doc)
			res["message"] = "This employee already has a log with the same timestamp"
		else:
			res["message"] = "Go Head to CLock in out"
			res["result"] = True

		return res



#custom method validate_attendance_date


	@frappe.whitelist()
	def validate_attendance_date(self):
		company='Limkokwing University Creative Technology'
		time = self.time.split(" ")[1]
		attendance_date = self.time.split(" ")[0]
		res = {
			"result" : False , 
			"message" : "",
		}
		date_of_joining = frappe.db.get_value("Employee", self.employee, "date_of_joining")
		if getdate(attendance_date) > getdate(nowdate()):
			res["result"] = False
			res["message"] = "Attendance can not be marked for future dates "
		elif date_of_joining and getdate(attendance_date) < getdate(date_of_joining):
			res["message"] = "date can not be less than employee's joining date "
			res["result"] = False
		else:
			res["message"] = "Everything oK"
			res["result"] = True
		return res


#custom method valiate_today_attendance


	@frappe.whitelist()
	def valiate_today_attendance(self):
		# submitte = 1 , draft = 0 . cancelled = 2 , new 3
		time = self.time.split(" ")[1]
		attendance_date = self.time.split(" ")[0]
		res = {
			"message": "",
			"result" : 0,
			"data"  :{"name" : None}
		}
		result = frappe.get_all("Attendance", 
			filters = [
				["employee" , "=", self.employee],
				["docstatus",  "!=", 2],
				["attendance_date" , "=",attendance_date]
			],
				fields = ["name","docstatus"] 
			);
		if result:
			if result[0].get("docstatus") == 1:
				print("Update Submitted Attendnce. ")
				res["result"] = "Submitted"
				res["result"] = 1
				res["data"].update({ "name" : result[0].get("name")})

			elif result[0].get("docstatus") == 0:
				res["result"] = "Draft"
				res["result"] = 0
				res["data"]  = {"name" : result[0].get("name")}

			elif result[0].get("docstatus") == 2:
				res["result"] = "Cancelled"
				res["result"] = 2
				res["data"]  = {"name" : result[0].get("name")}
			else:
				res["result"] = 3
		else:
			res["result"] = 3


		return res




#custom method check_holiday_record



	@frappe.whitelist()
	def check_holiday_record(self):
		time = self.time.split(" ")[1]
		attendance_date = self.time.split(" ")[0]
		res = {
			"message" : "",
			"result" : False
		}

		holiday_record = frappe.get_all("HRMS Holidays",
						filters = [
						["company","=", frappe.defaults.get_user_default("Company")],
						["holiday_date","=",attendance_date ],
						],
						fields = ["name"]
		)
		if holiday_record:
			res["message"] = "Holiday Found"
			res["result"]  = True
		else:
			res["message"] = "Holiday Not Found"

		return res

#custom method check_leave_record


	def check_leave_record(self):
		time = self.time.split(" ")[1]
		attendance_date = self.time.split(" ")[0]
		res = {
			"message" : "",
			"result" : False,
			"day" : 0 # 1 full day 2 half day
		}

		leave_record = frappe.get_all("HRMS Leave Application",
						filters = [
						["employee_id","=", self.employee] , 
						["application_status","=", "Approved"],
						["start_date","<=", attendance_date ],
						["end_date",">=", attendance_date ]
						],
						fields = ["leave_period","name"]
		)

		if leave_record:
			if leave_record[0].get("leave_period") == "Half Day":
				res["message"] = "Leave Found Half Day"
				res["result"] = True
				res["day"] = 2
			if leave_record[0].get("leave_period") == "Full Day":
				res["message"] = "Leave Found Full Day"
				res["result"] = True
				res["day"] = 1
		return res




#custom method create_new_attendance


	@frappe.whitelist()
	def create_new_attendance(self):
		time = self.time.split(" ")[1]
		attendance_date = self.time.split(" ")[0]

		res = {
			"message" : "",
			"success" : False,
			"update" : 0,
			"saved" :0,
			"overtime" : 0,
			"result" : False,
			"data" : []

			}

		doc = frappe.new_doc("Attendance")
		if doc:
			check_contract = get_contract_detail(self.employee)
			if check_contract.get("result") == False:
				res["message"] = check_contract.get("message")
			else:
				check_contract = check_contract.get("data")
				if check_contract:
					holiday = self.check_holiday_record()
					if holiday.get("result") == False:
						print("Sorry Not Found Holiday")
					else:
						print(" Yes Holiday ")
						doc.status =  "Holiday"
						doc.overall_status =  "Holiday"
						doc.m_status =  "Holiday"
						doc.overall_status =  "Holiday"

					leave = self.check_leave_record()
					if leave.get("result") == False:
						print("Sorry Not Found Leave")
					else:
						frappe.msgprint(" Found Leave ")
						if leave.get("day") == 1:
							doc.status =  "On Leave"
							doc.overall_status =  "On Leave"
							doc.m_status =  "On Leave"
							doc.overall_status =  "On Leave"
						if leave.get("day") == 2:
							doc.status =  "Half Day"
							doc.overall_status =  "Half Day"
							doc.m_status =  "Half Day"
							doc.overall_status =  "Half Day"



					doc.contract = check_contract.get("name")
					doc.employee =  self.employee
					doc.company = check_contract.get("company")
					alphabet_day = str(findDay(attendance_date)) # Work Hour Template
					time_in_list = ["00:00:00","00:00:0","0:00:00"]	
					work_hour_template = []
					work_hours_detail = {}
					if check_contract.get("work_hour_template"):
						work_hour_template = get_work_hour_template_table_genaral(check_contract.get("work_hour_template"))
					if check_contract.get("custom_work_hour_template"):
						work_hour_template = get_work_hour_template_table_custom(check_contract.get("name"))
					work_hours_detail  = set_hours_detail(work_hour_template)
					if work_hours_detail:
						matched_day = work_hours_detail.get(str(alphabet_day))
						if matched_day:
							if not matched_day.get("has_start_time"):
								print("Rest day")
								doc.status = "Rest Day"
								doc.m_status = "Rest Day"
								doc.overall_status =  "Rest Day"
							doc.total_job_hour = "00:00:00"
							start_time =  str(matched_day.get("start_time"))
							if attendance_date:
								doc.attendance_date = attendance_date
								if time:
									if time not in time_in_list:
										doc.check_in_status = "IN"
										doc.first_time_in = time
										doc.last_time_out = "00:00:00"
										doc.early_exit = 0
										doc.time_out = "00:00:00"
										doc.early_exist_time  = "00:00:00"
										doc.time_in = time
										doc.overall_status =  "Attended"
										doc.last_time_out = "00:00:00"
										doc.total_work_hour = "00:00:00"
										if datetime.strptime(str(time), "%H:%M:%S") > datetime.strptime(str("09:30:00"), "%H:%M:%S"):
											doc.late_entry = 1
											doc.early_exist_time = "00:00:00"
											doc.over_time = "00:00:00"
											doc.late_entry_time = count_late_time(str(time) , str(start_time))
										if doc.late_entry:
											print("")
											if doc.status not in ["On Leave", "Half Day", "Holiday", "Rest Day"]:
												doc.m_status = "Late Clock In"
												doc.overall_status =  "On Duty"
												doc.status = "Late Clock In"
										if doc.late_entry == 0:
											doc.early_exist_time = "00:00:00"
											doc.over_time = "00:00:00"
											if doc.status not in ["On Leave", "Half Day", "Holiday", "Rest Day"]:
												doc.m_status = "On Duty"
												doc.overall_status =  "On Duty"
												doc.status = "On Duty"
											doc.late_entry_time = "00:00:00"
											doc.ignore_validate = True
										doc.insert(
												ignore_permissions=True, # ignore write permissions during insert
												# ignore_mandatory=True # insert even if mandatory fields are not set
											)
										frappe.db.commit()
										res["message"] = "Attendance Saved"
										res["success"] = True
										res["status"] = doc.status
										res["saved"] = 1
									else:
										res["message"] = "Time Is 00:00:00"
										res["success"] = False
								else:
									res["message"] = "Time In is Missing"
									res["success"] = False
							else:
								res["message"] = "Attendance Missed"
								res["success"] = False
					else:
						res["message"] = "Work Hour Detail is Null"
						res["success"] = False
				else:
					res["message"] = "Employee Has No Default Contract FOUND"
					res["success"] = False
		else:
			res["message"] = "Attendance Doctype Not Found"
		
		frappe.response["Response"] = res







#custom method update_attendance

	def update_attendance(self, name):
		res = {
			"message" : "",
			"success" : False,
			"update" : 0,
			"saved" :0,
			"overtime" : 0,
			"data" : []
			}
		time = self.time.split(" ")[1]
		attendance_date = self.time.split(" ")[0]
		doc = frappe.get_doc("Attendance", name)
		if doc:
			total_work_hour_previous = doc.total_work_hour
			time_in_list = ["00:00:00","00:00:0","0:00:00"]
			doc.attendance_date_out = attendance_date 
			if doc.attendance_date and attendance_date:
				if time in time_in_list:
					res["message"] = "Time In Is Missing"
				else:
					if time not in time_in_list:
						if doc.time_in not in time_in_list:
							doc.last_time_out = time
							doc.time_out = time
							doc.total_work_hour = time_diff_in_hours(doc.time_in , time)
							doc.last_time_out = time
							if datetime.strptime(str(doc.total_work_hour), "%H:%M:%S") >= datetime.strptime(str("10:00:00"), "%H:%M:%S"):
								doc.over_work = 1
								if doc.status not in ["On Leave", "Holiday", "Rest Day"]:
									doc.m_status = "late Clock Out"
									doc.overall_status =  "Attended"
							else:
								doc.over_work = 0;
							if datetime.strptime(str(doc.total_work_hour), "%H:%M:%S") <= datetime.strptime(str("08:59:00"), "%H:%M:%S"):
								doc.early_exit = 1;
							else:
								doc.early_exit = 0;
							doc.check_in_status = "OUT" 
							doc.overall_status =  "Attended"
							doc.docstatus = 1;
							doc.ignore_validate = True
							doc.save(
								ignore_permissions=True

								)
							frappe.db.commit()
							res["message"] = "Attendance Updated"
							res["success"] = True
							res["status"] = doc.status
							res["updated"] = 1
						else:
							res["message"] = "Time In is Missing in Attendance. "
					else:
						res["message"] = "Time is Missing Or Null"
			else:
				res["message"] = "Attendance Date is mising"
		else:
			res["message"] = "Attendance Name Not FOUND"

		# return res
		frappe.response["Response"] = res


#custom method update_after_submitted

	def update_after_submitted(self, name = None, log_type  =  None):
		res = {
			"message" : "",
			"success" : False,
			"update" : 0,
			"saved" :0,
			"overtime" : 0,
			"data" : []
			}
		time = str(self.time).split(" ")
		attendance_date = time[0]
		time = time[1]
		update_doc = frappe.get_doc("Attendance", name )
		if update_doc:
			total_work_hour_previous = update_doc.total_work_hour
			time_in_list = ["00:00:00","00:00:0","0:00:00"]
			if log_type == "IN":
				print("In")
				if attendance_date:
					if time in time_in_list:
						res["message"] = "Time In Is Missing"
					else:
						print("")
						update_doc.last_time_out = "00:00:00"
						update_doc.early_exit = 0
						update_doc.time_out = "00:00:00"
						update_doc.early_exist_time  = "00:00:00"
						update_doc.time_in = time
						update_doc.last_time_out = "00:00:00"
						update_doc.first_time_in = time
						if datetime.strptime(str(time), "%H:%M:%S") > datetime.strptime(str("09:30:00"), "%H:%M:%S"):
							update_doc.late_entry = 1
							update_doc.early_exist_time = "00:00:00"
							update_doc.over_time = "00:00:00"
							if update_doc.status not in  ["On Leave", "Holiday", "Rest Day"]:
								update_doc.m_status = "Late Clock In"
								update_doc.overall_status =  "On Duty"
						else:
							update_doc.early_exist_time = "00:00:00"
							update_doc.over_time = "00:00:00"
							if update_doc.status not in  ["On Leave", "Holiday", "Rest Day"]:
								update_doc.m_status = "On Duty"
								update_doc.overall_status =  "On Duty"
							update_doc.late_entry_time = "00:00:00"
						update_doc.check_in_status = "IN"
						update_doc.save()
						res["message"] =  "Updated Attendanced" 
						res["updated"] =  1 
						res["status"] = update_doc.status
						res["mstatus"] = update_doc.m_status
						res["overall_status"] = update_doc.overall_status
						res["success"] =  True

				else:
					res["message"] = "Attendance date is mis"
			else:
				print("out")
				if update_doc.get("time_in") in time_in_list:
					res["message"] = "Time In Is Missing"
				else:
					if time in time_in_list:
						res["message"] = "Time out Is Missing"
					else:
						print("out Data")
						update_doc.attendance_date_out =attendance_date
						update_doc.last_time_out = time
						update_doc.time_out = time
						# new_total_work_hour = count_late_time(str(str(time),str(update_doc.get("time_in"))))
						new_total_work_hour = time_diff_in_hours(update_doc.time_in , time)
						update_doc.total_work_hour = addition_total_work_hour(str(total_work_hour_previous), str(new_total_work_hour))
						if datetime.strptime(str(update_doc.total_work_hour), "%H:%M:%S") >= datetime.strptime(str("10:00:00"), "%H:%M:%S"):
							res["overtime"] = 1
							res["message"] = "Over Time found. Please Fill the Late Clock Out Form"
							if update_doc.status not in  ["On Leave", "Holiday", "Rest Day"]:
								update_doc.m_status = "Late Clock Out"
								update_doc.overall_status =  "Attended"
							update_doc.over_work = 1
							# update_doc.over_time = count_late_time(str(update_doc.total_work_hour) , str("9:00:00"))
						if datetime.strptime(str(update_doc.total_work_hour), "%H:%M:%S") < datetime.strptime(str("8:59:00"), "%H:%M:%S"):
							update_doc.early_exit = 1
							if update_doc.status not in  ["On Leave", "Holiday", "Rest Day"]:
								update_doc.m_status = "Early Clock Out"
								update_doc.overall_status =  "Attended"
						update_doc.check_in_status = "OUT"
						update_doc.save(ignore_permissions=True)
						res["message"] =  "Updated Attendance" 
						res["updated"] =  1 
						res["status"] = update_doc.status
						res["mstatus"] = update_doc.m_status
						res["overall_status"] = update_doc.overall_status
						res["success"] =  True

		else:
			res["message"] = "Attendance not Found"
		frappe.response["Response"] = res




















#custom method get_contract_detail


@frappe.whitelist()
def get_contract_detail(employee_id,  company = "Limkokwing University Creative Technology"):
	res = {
		"message": "",
		"result": False,
		"data" : [],

	}
	contract = frappe.db.get_value("Contract", 
		{"party_name" : employee_id, "status" :"Active", "default_contract" : 1 },
		["name" , "end_date" ,"start_date","party_name", "staff_category", "custom_work_hour_template", "department", 
		"status", "default_contract","contract_type","company","work_hour_template","team","supervisor","employement_type",
		"job_title" , 
		"team_name" , "team_leader" , "team_leader_name"
		] , as_dict  =1)
	if contract:
		if contract.get("team"):
			team = frappe.db.get_value("HRMS Teams", 
				{"name" : contract.get("team")},
				["team_name" ,"team_leader","team_leader_name"] , as_dict  =1)
			if team:
				contract["team_name"] = team.get("team_name")
				contract["team_leader"] = team.get("team_leader")
				contract["team_leader_name"] = team.get("team_leader_name")
		res["data"] = contract 
		res["message"] = "Yes Contract Found" 
		res["result"] = True
	else:
		res["result"] = False
		res["message"] = "Sorry Contract Not Found" 

	return res


#custom method get_work_hour_template_table_genaral

def get_work_hour_template_table_genaral(name):
	doc = frappe.get_doc("Work Hour Template",name)
	data = []	 
	if doc.get("work_hours"):
		return doc.get("work_hours")
	return data



#custom method get_work_hour_template_table_custom

def get_work_hour_template_table_custom(name):
	doc = frappe.get_doc("Contract",name)
	data = []	 
	if doc.get("work_hour_template_detail"):
		return doc.get("work_hour_template_detail")
	return data


#custom method

def addition_total_work_hour(prevous_hour = "00:00:00" , current_hour = "00:00:00"):
	import functools
	timeList = [prevous_hour,current_hour] # notice additional 21 hours!
	sum_fnc=lambda ttt:(lambda a:'%02d:%02d:%02d' % (divmod(divmod(a,60)[0],60)+
		(divmod(a,60)[1],))) ((lambda a:functools.reduce(lambda x,y:x+y[0]*3600+y[1]*60+y[2],a,0))((lambda a:[list(map(int,i.split()[-1].split(':'))) for i in a])(ttt)))

	result = sum_fnc(timeList)  # -> '30:40:11'
	return result

#custom method


@frappe.whitelist()
def set_hours_detail(work_hour_template):
	work_hours_detail = {}
	for i in work_hour_template:
		work_hours_detail.update(
			{str(i.day):
			{
			"day" : i.day,"start_time" : i.start_time,
			"work_hours" : i.work_hours, "has_start_time" : i.has_start_time
			}
			})
	return work_hours_detail





#custom method

@frappe.whitelist()
def time_diff_in_hours(time_in , time_out):
	import datetime
	start = datetime.datetime.strptime(str(time_in), '%H:%M:%S')
	end = datetime.datetime.strptime(str(time_out), '%H:%M:%S')
	diff = (end - start)
	diff.seconds/60
	return diff





#custom method

@frappe.whitelist(allow_guest=True)
def findDay(date):
	# born = datetime.strptime(date, '%d-%m-%Y').weekday()
	born = datetime.strptime(str(date), '%Y-%m-%d').weekday()
	return (calendar.day_name[born])


def count_late_time(i , s):
	import datetime
	diff = 0.0
	i = datetime.datetime.strptime(i, '%H:%M:%S')
	s = datetime.datetime.strptime(s, '%H:%M:%S')
	diff = (i - s)
	diff.seconds/60
	return diff




