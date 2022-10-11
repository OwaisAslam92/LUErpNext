# Copyright (c) 2015, Frappe Technologies Pvt. Ltd. and Contributors
# License: GNU General Public License v3. See license.txt



from __future__ import unicode_literals
import frappe

import datetime
import calendar
from datetime import datetime, date, timedelta
from datetime import *;
from dateutil.relativedelta import *
import dateutil.relativedelta
from frappe.utils import getdate, nowdate, get_first_day, get_last_day
from frappe import _
from frappe.model.document import Document
from frappe.utils import cstr

from frappe.utils.background_jobs import enqueue
import json

class Attendance(Document): 
#custom method

	def validate(self):
		self.validate_attendance_date()
		self.set_contract_detail()

		validate_today = self.valiate_today_attendance()
		result = validate_today.get("result")
		if result == 1:
			frappe.msgprint("Record is ---  submitted")
			update_submitted_attendance()
			# d = validate_today.get("data").get("name")
			# if d:
				# frappe.msgprint("Record is submitted")
				# self.update_attendance()
				# self.update_after_submitted(d, log_type)
		elif result == 2:
			print("")
		elif result == 0:
			d = validate_today.get("data").get("name")
			if d:
				# self.update_attendance()
				frappe.msgprint("UPdate Data")
				self.update_submitted_attendance()
		elif result == 3:
			frappe.msgprint("Create New Data")
			self.set_contract_detail()
			self.create_new_attendance()

		else:
			self.set_contract_detail()
			self.create_new_attendance()
			frappe.msgprint("Create New Data")

#custom method create_new_attendance

	@frappe.whitelist()
	def create_new_attendance(self):
		if self.contract:
			frappe.msgprint("Yes Contract Found. ")
			holiday = self.check_holiday_record()
			if holiday.get("result") == False:
				print("Sorry Not Found Holiday")
			else:
				print(" Yes Holiday ")
				self.status =  "Holiday"
				self.overall_status = "Holiday"
				self.m_status =  "Holiday"
				self.overall_status = "Holiday"

			leave = self.check_leave_record()
			if leave.get("result") == False:
				print("Sorry Not Found Leave")
			else:
				frappe.msgprint(" Found Leave")
				if leave.get("day") == 1:
					self.status =  "On Leave"
					self.overall_status = "On Leave"
					self.m_status =  "On Leave"
					self.overall_status = "On Leave"
				if leave.get("day") == 2:
					self.status =  "Half Day"
					self.overall_status = "Half Day"
					self.m_status =  "Half Day"
					self.overall_status = "Half Day"
			alphabet_day = self.findDay() # Work Hour Template
			time_in_list = ["00:00:00","00:00:0","0:00:00"]	
			work_hour_template = []
			work_hours_detail = {}
			if self.work_hour_template:
				work_hour_template = get_work_hour_template_table_genaral(self.work_hour_template)
			if self.custom_work_hour_template:
				work_hour_template = get_work_hour_template_table_custom(self.contract)
				work_hours_detail  = set_hours_detail(work_hour_template)
				if work_hours_detail:
					print("Yes Work Hour Found")
					matched_day = work_hours_detail.get(str(alphabet_day))
					if matched_day:
						if not matched_day.get("has_start_time"):
							print("Rest day")
							self.status = "Rest Day"
							self.overall_status = "Rest Day"
							self.m_status = "Rest Day"
							self.overall_status = "Rest Day"
						start_time =  str(matched_day.get("start_time"))
						if self.attendance_date:
							if str(self.time_in) in time_in_list and str(self.time_out) in time_in_list:
								frappe.throw("Time-in-out are missed")
							else:
								if str(self.time_in) not in time_in_list and str(self.time_out) in time_in_list:
									frappe.msgprint("Self Time not in TimeInList and timeout in timeinlist ")
									self.check_in_status = "IN"
									self.first_time_in = self.time_in
									self.last_time_out = "00:00:00"
									self.early_exit = 0
									self.over_time = "00:00:00" 
									self.over_work = 0
									self.overall_status = "Attended"
									self.time_out = "00:00:00"
									self.early_exist_time  = "00:00:00"
									self.last_time_out = "00:00:00"
									self.total_work_hour = "00:00:00"
								elif str(self.time_in) not in time_in_list and str(self.time_out) not in time_in_list:
									frappe.msgprint("Self Time not in TimeInList and timeout not in timeinlist ")
									self.check_in_status = "OUT"
									self.overall_status = "Attended"
									self.first_time_in = self.time_in
									self.last_time_out = self.time_out
									self.total_work_hour = time_diff_in_hours(str(self.time_in) ,str(self.time_out))
									if datetime.strptime(str(self.total_work_hour), "%H:%M:%S") >= datetime.strptime(str("10:00:00"), "%H:%M:%S"):
										self.over_work = 1
										if self.status not in ["On Leave", "Holiday", "Rest Day"]:
											self.m_status = "late Clock Out"
											self.overall_status = "Attended"
											frappe.msgprint("Late Clock Out. Please Fil The Reason.")
									else:
										self.over_work = 0;
									if datetime.strptime(str(self.total_work_hour), "%H:%M:%S") <= datetime.strptime(str("08:59:00"), "%H:%M:%S"):
										self.early_exit = 1;
										if start_time not in time_in_list:
											self.late_entry_time = count_late_time(str(self.time_in) , str(start_time))
										else:
											self.late_entry_time = "00:00:00"
									else:
										self.early_exit = 0;
									self.docstatus = 1;
								if datetime.strptime(str(self.time_in), "%H:%M:%S") > datetime.strptime(str("09:30:00"), "%H:%M:%S"):
									self.late_entry = 1
									if self.late_entry:
										print("")
										if self.status not in ["On Leave", "Half Day", "Holiday", "Rest Day"]:
											self.m_status = "Late Clock In"
											self.overall_status = "Attended"
											self.status = "Late Clock In"
									if self.late_entry == 0:
										self.early_exist_time = "00:00:00"
										self.over_time = "00:00:00"
										if self.status not in ["On Leave", "Half Day", "Holiday", "Rest Day"]:
											self.m_status = "On Duty"
											self.overall_status = "Attended"
											self.status = "On Duty"
										self.late_entry_time = "00:00:00"

						else:
							frappe.throw("Attendance date is missing. ")
				else:
					frappe.throw("Work Hour Not Found. ")
		else:
			frappe.msgprint("Contract Not Found. ")



#custom method update_attendance

	@frappe.whitelist()
	def update_attendance(self):
		if self.contract:
			time_in_list = ["00:00:00","00:00:0","0:00:00"]	
			if self.attendance_date:
				self.attendance_date_out = self.attendance_date
				if str(self.time_in) in time_in_list and str(self.time_out) in time_in_list:
					frappe.throw("Time-in-out are missed")
				else:
					print("")
					if str(self.time_in) not in time_in_list and str(self.time_out) in time_in_list:
						frappe.msgprint("Self Time not in TimeInList and timeout in timeinlist ")
						self.check_in_status = "IN"
						self.first_time_in = self.time_in
						self.last_time_out = "00:00:00"
						self.early_exit = 0
						self.over_time = "00:00:00" 
						self.over_work = 0
						self.time_out = "00:00:00"
						self.overall_status = "Attended"
						self.early_exist_time  = "00:00:00"
						self.last_time_out = "00:00:00"
						self.total_work_hour = "00:00:00"
					elif str(self.time_in) not in time_in_list and str(self.time_out) not in time_in_list:
						frappe.msgprint("Self Time not in TimeInList and timeout not in timeinlist ")
						self.check_in_status = "OUT"
						self.overall_status = "Attended"
						self.first_time_in = self.time_in
						self.last_time_out = self.time_out
						self.total_work_hour = time_diff_in_hours(str(self.time_in) ,str(self.time_out))
						if datetime.strptime(str(self.total_work_hour), "%H:%M:%S") >= datetime.strptime(str("10:00:00"), "%H:%M:%S"):
							self.over_work = 1
							if self.status not in ["On Leave", "Holiday", "Rest Day"]:
								self.m_status = "late Clock Out"
								self.overall_status = "Attended"
								frappe.msgprint("Late Clock Out. Please Fil The Reason.")
						else:
							self.over_work = 0;
						if datetime.strptime(str(self.total_work_hour), "%H:%M:%S") <= datetime.strptime(str("08:59:00"), "%H:%M:%S"):
							self.early_exit = 1;
							# if start_time not in time_in_list:
							# 	self.late_entry_time = count_late_time(str(self.time_in) , str(start_time))
							# else:
							# 	self.late_entry_time = "00:00:00"
						else:
							self.early_exit = 0;
						self.docstatus = 1;
					if datetime.strptime(str(self.time_in), "%H:%M:%S") > datetime.strptime(str("09:30:00"), "%H:%M:%S"):
						self.late_entry = 1
						if self.late_entry:
							print("")
							if self.status not in ["On Leave", "Half Day", "Holiday", "Rest Day"]:
								self.m_status = "Late Clock In"
								self.overall_status = "Attended"
								self.status = "Late Clock In"
						if self.late_entry == 0:
							self.early_exist_time = "00:00:00"
							self.over_time = "00:00:00"
							if self.status not in ["On Leave", "Half Day", "Holiday", "Rest Day"]:
								self.m_status = "On Duty"
								self.overall_status = "Attended"
								self.status = "On Duty"
							self.late_entry_time = "00:00:00"
			else:
				frappe.throw("Attendance Date is missed")
		else:
			frappe.throw("Contract is Missed.")





#custom method update_after_submitted



	def update_after_submitted(self, method):
		res = {
			"message" : "",
			"success" : False,
			"update" : 0,
			"saved" :0,
			"overtime" : 0,
			"data" : []
			}
		time = str(self.clock_out_time)
		update_doc = frappe.get_doc("Attendance", self.attendance_id)
		if update_doc:
			total_work_hour_previous = update_doc.total_work_hour
			time_in_list = ["00:00:00","00:00:0","0:00:00"]
			if update_doc.get("time_in") in time_in_list:
				res["message"] = "Time In Is Missing"
			else:
				if time in time_in_list:
					res["message"] = "Time out Is Missing"
				else:
					update_doc.attendance_date_out = self.clock_out_date
					update_doc.last_time_out = self.clock_out_time
					update_doc.time_out = self.clock_out_time
					new_total_work_hour = time_diff_in_hours(update_doc.time_in , time)
					update_doc.total_work_hour = addition_total_work_hour(str(total_work_hour_previous), str(new_total_work_hour))
					if datetime.strptime(str(update_doc.total_work_hour), "%H:%M:%S") >= datetime.strptime(str("10:00:00"), "%H:%M:%S"):
						res["overtime"] = 0
						res["message"] = "----"
						if update_doc.status not in  ["On Leave", "Holiday", "Rest Day"]:
							update_doc.m_status = "Late Clock Out"
							update_doc.overall_status = "Attended"
						update_doc.over_work = 1
					if datetime.strptime(str(update_doc.total_work_hour), "%H:%M:%S") < datetime.strptime(str("8:59:00"), "%H:%M:%S"):
						update_doc.early_exit = 1
						if update_doc.status not in  ["On Leave", "Holiday", "Rest Day"]:
							update_doc.m_status = "Early Clock Out"
							update_doc.overall_status = "Attended"
					employee_checkin.log_type = "OUT"
					update_doc.save(ignore_permissions=True)
					frappe.db.commit()
					res["message"] =  "Updated Attendance" 
					res["updated"] =  1 
					res["status"] = update_doc.status
					res["mstatus"] = update_doc.m_status
					res["overall_status"] = update_doc.overall_status
					res["success"] =  True
		else:
			res["message"] = "Attendance not Found"
		frappe.response["Response"] = res









#custom method validate_attendance_date





	@frappe.whitelist()
	def validate_attendance_date(self):
		company='Limkokwing University Creative Technology'
		attendance_date = self.attendance_date
		date_of_joining = frappe.db.get_value("Employee", self.employee, "date_of_joining")
		if getdate(attendance_date) > getdate(nowdate()):
			frappe.throw(_(" Attendance can not be marked for future dates {} ").format(self.attendance_date))
			res["result"] = False
		elif date_of_joining and getdate(attendance_date) < getdate(date_of_joining):
			frappe.throw(_(" date can not be less than employee's joining date {} ").format(self.attendance_date))
			res["result"] = False
		else:
			frappe.msgprint("Date is Validated OK.")

#custom method valiate_today_attendance


	@frappe.whitelist()
	def valiate_today_attendance(self):
		res  = {
			"result" : 4,
			"message"  :"",
			"success" : False,
			"data" : {"name" : ""}
		}
		result = frappe.get_all("Attendance Test", 
			filters = [
				["employee" , "=", self.employee],
				["docstatus",  "!=", 2],
				["attendance_date" , "=",self.attendance_date]
			],
				fields = ["name","docstatus"] 
			);
		if result:
			if result[0].get("docstatus") == 1:
				print("Update Submitted Attendnce. ")
				res["message"] = "Submitted"
				res["result"] = 1
				res["data"].update({ "name" : result[0].get("name")})

			elif result[0].get("docstatus") == 0:
				res["message"] = "Draft"
				res["result"] = 0
				res["data"]  = {"name" : result[0].get("name")}

			elif result[0].get("docstatus") == 2:
				res["message"] = "Cancelled"
				res["result"] = 2
				res["data"]  = {"name" : result[0].get("name")}
			else:
				res["result"] = 3
		else:
			res["result"] = 3
		return res

#custom method set_contract_detail


	@frappe.whitelist()
	def set_contract_detail(self):
		check_contract = self.get_contract_detail()
		if check_contract.get("result") == False:
			frappe.throw(" {} ".format(check_contract.get("message")))
		else:
			frappe.msgprint(" Contact is Set Value. ")
			contract = check_contract.get("data")
			if contract:
				self.contract = contract.get("name")
				self.contract_type = contract.get("contract_type")
				self.employement_type = contract.get("employement_type")
				self.job_title = contract.get("job_title")
				self.staff_category = contract.get("staff_category")
				self.team = contract.get("team")
				self.user_team_name = contract.get("team_name")
				self.team_leader_id = contract.get("team_leader")
				self.team_leader = contract.get("team_leader_name")
				self.work_hour_template = contract.get("work_hour_template")
				self.custom_work_hour_template = contract.get("custom_work_hour_template")
				self.total_job_hour = contract.get("total_job_hour")
				# self.hrms_department = contract.get("department")





#custom method check_holiday_record


	@frappe.whitelist()
	def check_holiday_record(self):
		res = {
			"message" : "",
			"result" : False
		}

		holiday_record = frappe.get_all("HRMS Holidays",
						filters = [
						["company","=", frappe.defaults.get_user_default("Company")],
						["holiday_date","=",self.attendance_date ],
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
		res = {
			"message" : "",
			"result" : False,
			"day" : 0 # 1 full day 2 half day
		}

		leave_record = frappe.get_all("HRMS Leave Application",
						filters = [
						["employee_id","=", self.employee] , 
						["application_status","=", "Approved"],
						["start_date","<=", self.attendance_date ],
						["end_date",">=", self.attendance_date ]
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

#custom method get_contract_detail

	@frappe.whitelist()
	def get_contract_detail(self):
		res = {
			"message": "",
			"result": False,
			"data" : [],

		}
		contract = frappe.db.get_value("Contract", 
			{"party_name" : self.employee, "status" :"Active", "default_contract" : 1 },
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

#custom method addition_total_work_hour Count two time

	def addition_total_work_hour(prevous_hour = "00:00:00" , current_hour = "00:00:00"):
		import functools
		timeList = [prevous_hour,current_hour] # notice additional 21 hours!
		sum_fnc=lambda ttt:(lambda a:'%02d:%02d:%02d' % (divmod(divmod(a,60)[0],60)+
			(divmod(a,60)[1],))) ((lambda a:functools.reduce(lambda x,y:x+y[0]*3600+y[1]*60+y[2],a,0))((lambda a:[list(map(int,i.split()[-1].split(':'))) for i in a])(ttt)))

		result = sum_fnc(timeList)  # -> '30:40:11'
		return result





#custom method findDay from date


	@frappe.whitelist()
	def findDay(self):
		# born = datetime.strptime(date, '%d-%m-%Y').weekday()
		born = datetime.strptime(str(self.attendance_date), '%Y-%m-%d').weekday()
		return (calendar.day_name[born])




#custom method count_late_time count


def count_late_time(i , s):
	import datetime
	diff = 0.0
	i = datetime.datetime.strptime(i, '%H:%M:%S')
	s = datetime.datetime.strptime(s, '%H:%M:%S')
	diff = (i - s)
	diff.seconds/60
	return diff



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


#custom method set_hours_detail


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


#custom method time_diff_in_hours between two time


@frappe.whitelist()
def time_diff_in_hours(time_in , time_out):
	import datetime
	start = datetime.datetime.strptime(str(time_in), '%H:%M:%S')
	end = datetime.datetime.strptime(str(time_out), '%H:%M:%S')
	diff = (end - start)
	diff.seconds/60
	return diff

#custom method update_submitted_attendance 

@frappe.whitelist()
def update_submitted_attendance(doc, method):
	frappe.msgprint("Test Hook")
	if doc.name:
		doc = frappe.get_doc("Attendance Test", name)
		if doc.contract:
			time_in_list = ["00:00:00","00:00:0","0:00:00"]
			if doc.attendance_date:
				doc.attendance_date_out = doc.attendance_date
				if str(doc.time_in) in time_in_list and str(doc.time_out) in time_in_list:
					frappe.throw("Time-in-out are missed")
				else:
					print("")
					if str(doc.time_in) not in time_in_list and str(doc.time_out) in time_in_list:
						frappe.msgprint("Self Time not in TimeInList and timeout in timeinlist ")
						doc.check_in_status = "IN"
						doc.first_time_in = doc.time_in
						doc.last_time_out = "00:00:00"
						doc.early_exit = 0
						doc.over_time = "00:00:00" 
						doc.over_work = 0
						doc.time_out = "00:00:00"
						doc.overall_status = "Attended"
						doc.early_exist_time  = "00:00:00"
						doc.last_time_out = "00:00:00"
						doc.total_work_hour = "00:00:00"
					elif str(doc.time_in) not in time_in_list and str(doc.time_out) not in time_in_list:
						frappe.msgprint("Self Time not in TimeInList and timeout not in timeinlist ")
						doc.check_in_status = "OUT"
						doc.overall_status = "Attended"
						doc.first_time_in = doc.time_in
						doc.last_time_out = doc.time_out
						doc.total_work_hour = time_diff_in_hours(str(doc.time_in) ,str(doc.time_out))
						if datetime.strptime(str(doc.total_work_hour), "%H:%M:%S") >= datetime.strptime(str("10:00:00"), "%H:%M:%S"):
							doc.over_work = 1
							if doc.status not in ["On Leave", "Holiday", "Rest Day"]:
								doc.m_status = "late Clock Out"
								doc.overall_status = "Attended"
								frappe.msgprint("Late Clock Out. Please Fil The Reason.")
						else:
							doc.over_work = 0;
						if datetime.strptime(str(doc.total_work_hour), "%H:%M:%S") <= datetime.strptime(str("08:59:00"), "%H:%M:%S"):
							doc.early_exit = 1;
						else:
							doc.early_exit = 0;
						doc.docstatus = 1;
					if datetime.strptime(str(doc.time_in), "%H:%M:%S") > datetime.strptime(str("09:30:00"), "%H:%M:%S"):
						doc.late_entry = 1
						if doc.late_entry:
							print("")
							if doc.status not in ["On Leave", "Half Day", "Holiday", "Rest Day"]:
								doc.m_status = "Late Clock In"
								doc.overall_status = "Attended"
								doc.status = "Late Clock In"
								doc.overall_status = "Attended"
						if doc.late_entry == 0:
							doc.early_exist_time = "00:00:00"
							doc.over_time = "00:00:00"
							if doc.status not in ["On Leave", "Half Day", "Holiday", "Rest Day"]:
								doc.m_status = "On Duty"
								doc.overall_status = "Attended"
								doc.status = "On Duty"
								doc.overall_status = "Attended"
							doc.late_entry_time = "00:00:00"
					doc.save()
					doc.ignore_validate = True
					doc.save(
					ignore_permissions=True, # ignore write permissions during insert
					ignore_mandatory=True # insert even if mandatory fields are not set
					)
					frappe.db.commit()


			else:
				frappe.throw("Attendance Date is missed")
		else:
			frappe.throw("Contract is Missed.")



#custom method for test
@frappe.whitelist()
def test():
	return "ok"

