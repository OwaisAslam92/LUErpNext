# -*- coding: utf-8 -*-
# Copyright (c) 2018, Frappe Technologies Pvt. Ltd. and contributors
# For license information, please see license.txt

from __future__ import unicode_literals

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, now_datetime, nowdate
from hrms.leaves_api import creating_employees_leaves_data

#from hrms.leaves_api import creating_employees_leaves_data


import datetime
import calendar
from datetime import datetime, date, timedelta
from datetime import *;
from dateutil.relativedelta import *
import dateutil.relativedelta




class Contract(Document):
	def autoname(self):
		name = self.party_name
		if self.contract_template:
			name += " - {} Agreement".format(self.contract_template)

		# If identical, append contract name with the next number in the iteration
		if frappe.db.exists("Contract", name):
			count = len(frappe.get_all("Contract", filters={"name": ["like", "%{}%".format(name)]}))
			name = "{} - {}".format(name, count)
		self.name = _(name)

	def after_insert(self):	
		if self.team:
			doc = frappe.get_doc("HRMS Teams", self.team)			
			doc.append("user_staff",{
				"employee": self.party_name
			})
			doc.save() 

		if not frappe.db.get_value("Employee", {"name":  self.party_name},"user_id"):
			create_employee_user(self.party_name, self.company)	
			
		
		# if self.job_title:
		# 	self.create_advancement_record()

		
   
	def validate(self):
		self.validate_dates()
		if self.status != 'Left':
			if self.is_signed:
				self.status = get_status(self.start_date, self.end_date)
			else:
				self.status = "Unsigned"

		self.save_team_in_hrms_team()
		self.add_role_in_users_roles()
		if self.job_title:
			self.add_employee_in_job_position()
		self.set_custom_work_hour_template()
		#creating_employees_leaves_data(self.party_name)		

	#def on_update():
	#	pass

	# def save(self):
	# 	# frappe.msgprint("After Saved")
	# 	# self.save_team_in_hrms_team()
	# 	self.create_advancement_record()
	# 	# self.update_contract_status()
	# 	# self.update_fulfilment_status()

	# 	# self.save_employee_in_working_hour_template()
	# 	# self.add_role_in_users_roles()

	#custom method for set hour
	def set_custom_work_hour_template(self):
		if self.custom_work_hour_template:
			work_hours = self.work_hour_template_detail
			time_in_list = ["00:00:00","00:00:0","0:00:00"]
			for i in range(len(work_hours)):				
				if not work_hours[i].get("start_time") in time_in_list and work_hours[i].get("work_hours"):
					in_time = datetime.strptime(str(work_hours[i].get("start_time")) + " " + str(work_hours[i].get("time_type")), "%I:%M:%S %p")
					out_time = datetime.strftime(in_time, "%H:%M:%S")
					current_date_and_time = datetime.strptime(str(out_time), "%H:%M:%S")
					row  = {
					"day": work_hours[i].get("day") ,
					# "end_time" : str(current_date_and_time + timedelta(hours = int(work_hours[i].get("work_hours")))).split(" ")[1],
					"end_time" : str(current_date_and_time + timedelta(hours = float(work_hours[i].get("work_hours")))).split(" ")[1],
					"has_start_time" : 1}
					self.work_hour_template_detail[i].update(row)
				else:
					row  = {"end_time" : "0:00:00"}
					self.work_hour_template_detail[i].update(row)

	# def before_update_after_submit(self):
	# 	self.update_contract_status()
	# 	self.update_fulfilment_status()

	def validate_dates(self):
		if self.end_date and self.end_date < self.start_date:
			frappe.throw(_("End Date cannot be before Start Date."))


	def update_contract_status(self):
		if self.is_signed:
			self.status = get_status(self.start_date, self.end_date)
		else:
			self.status = "Unsigned"

	def update_fulfilment_status(self):
		fulfilment_status = "N/A"

		if self.requires_fulfilment:
			fulfilment_progress = self.get_fulfilment_progress()

			if not fulfilment_progress:
				fulfilment_status = "Unfulfilled"
			elif fulfilment_progress < len(self.fulfilment_terms):
				fulfilment_status = "Partially Fulfilled"
			elif fulfilment_progress == len(self.fulfilment_terms):
				fulfilment_status = "Fulfilled"

			if fulfilment_status != "Fulfilled" and self.fulfilment_deadline:
				now_date = getdate(nowdate())
				deadline_date = getdate(self.fulfilment_deadline)

				if now_date > deadline_date:
					fulfilment_status = "Lapsed"

		self.fulfilment_status = fulfilment_status

	def get_fulfilment_progress(self):
		return len([term for term in self.fulfilment_terms if term.fulfilled])


	#custom method assigned job inside the job

	def add_employee_in_job_position(self):
		check = frappe.get_all('Job Position',
				filters = [
							["company","=",  self.company ],
							['name',  '=', self.job_title],
							['Employee Staff', 'employee', '=', self.party_name],
						],
						fields = ["name"]
						)
		if not check:
			doc = frappe.get_doc("Job Position", self.job_title)
			doc.append("user_staff",{
			"employee": self.party_name,
			})
			doc.save(ignore_permissions=True)
			frappe.db.commit()

	#custom method Created advancment doc records

	def save_team_in_hrms_team(self):
		if self.team:
			staff =  frappe.db.get_value("Employee Staff", 
				{
				"parent": self.team,
				"parentfield": "user_staff",
				"parenttype": "HRMS Teams",
				"employee": self.party_name
				}, "name")
			if not staff:
				new = frappe.new_doc("Employee Staff")
				new.parent = self.team
				new.parentfield = "user_staff"
				new.parenttype = "HRMS Teams"
				new.employee  = self.party_name
				new.employee_name  = self.employee_name
				new.insert(ignore_permissions=True,ignore_mandatory=True)    				
				frappe.db.commit()
				frappe.msgprint("Staff Updated in Team.")
			else:
				#frappe.msgprint("Team already exsit")
				return True


	#custom method aassigned name employee inside the tempalte

	def save_employee_in_working_hour_template(self):
		frappe.msgprint(" Working Hour Tempplate Employee Set ")		
		if not self.custom_work_hour_template:		
			d =  frappe.db.get_value("Employee Staff", 
		        {
		            "parent":self.work_hour_template,
		            "parentfield": "user_staff",
		            "parenttype": "Work Hour Template",
		            "employee": self.party_name,
		        }, "name")
			if d:
				frappe.msgprint(" Employee Already Exsited in the Work Hour Template.  ")
			else:
				frappe.msgprint(" Employee will be add ")
				if self.work_hour_template:
					template =  frappe.db.get_value("Work Hour Template", { "name" : self.work_hour_template }, "name")
					if template:
						new = frappe.new_doc("Employee Staff")
						new.parent =  self.work_hour_template
						new.parentfield = "user_staff"
						new.parenttype =  "Work Hour Template"
						new.employee =  self.party_name
						new.save()
						frappe.db.commit()
						frappe.msgprint(" Employee Saved in Working Hour Template ")
					else:
						frappe.msgprint("Employee Not Found in Working Hour Template Or Null ")
				else:
					frappe.msgprint("Work Hour Field is null ")



	#custom method assigned Add USer role
	@frappe.whitelist()
	def add_role_in_users_roles(self):
		if self.employee_role and self.company:
			new_roles = []
			for i in self.employee_role:
				new_roles.append(i.get("role"))
			roles = tuple(new_roles)
			if len(roles)	== 1:
				roles = str(roles).replace(",", "") 	
    		
			frappe.db.sql(f"delete from `tabEmployee Staff` where employee= '{self.party_name}' and parenttype='User Roles' and parent not in {roles}")
			#return new_roles
			for i in self.employee_role:
				check = frappe.db.sql("select r.name from `tabUser Roles` r join `tabEmployee Staff` s on r.name=s.parent where company = '{}' and s.parenttype='User Roles' and s.parent = '{}' and r.name = '{}' and s.employee = '{}'".format(self.company,i.get("role"),i.get("role"),self.party_name),as_dict=True,debug= False)
				# check = frappe.get_all('User Roles',
				# 		filters = [
				# 					["company","=", self.company or frappe.defaults.get_user_default("Company")],
				# 					['name',  '=', i.get("name")],
				# 					['Employee Staff', 'employee', '=', self.party_name],
				# 				],
				# 				fields = ["name"]
				# 				)
				if not check:
					doc = frappe.get_doc("User Roles", i.get("role") )
					if doc:
						doc.append("user_staff",{"employee":self.party_name})
					#return doc
						doc.save(ignore_permissions=True)
						frappe.db.commit()



def get_status(start_date, end_date):
	"""
	Get a Contract's status based on the start, current and end dates

	Args:
		start_date (str): The start date of the contract
		end_date (str): The end date of the contract

	Returns:
		str: 'Active' if within range, otherwise 'Inactive'
	"""

	if not end_date:
		return "Active"

	start_date = getdate(start_date)
	end_date = getdate(end_date)
	now_date = getdate(nowdate())

	return "Active" if start_date <= now_date <= end_date else "Inactive"

# custom method . update contract status base on date
def update_status_for_contracts():
	"""
	Run the daily hook to update the statuses for all signed
	and submitted Contracts
	"""

	contracts = frappe.get_all("Contract",
								filters={"is_signed": True,
										"docstatus": 0,"default_contract": "1"},
								fields=["name", "status","start_date", "end_date","staff_category","party_name"])

	for contract in contracts:
		status = get_status(contract.get("start_date"),contract.get("end_date"))
		if status != contract.get("status"):
			frappe.db.set_value("Contract", contract.get("name"), "status", status)
			frappe.db.set_value("Employee", contract.get("party_name"), "status", status)
			#frappe.db.set_value("Employee", contract.get("name"), "contract_start_date", contract.get("start_date"))
			#frappe.db.set_value("Employee", contract.get("name"), "contract_end_date", contract.get("end_date"))
			#frappe.db.set_value("Employee", contract.get("name"), "staff_category", contract.get("staff_category"))  


#def check_default_cntract(doc, method):

	#custom method get work hour template detail
@frappe.whitelist()
def get_work_hour_template_detail(work_hour_template):
	doc = frappe.get_doc("Work Hour Template", work_hour_template)
	data = None
	if doc:
		data = {
		"name" : doc.get("name"),
		"work_hours" : []
		}
		for i in range(len(doc.work_hours)):
			data["work_hours"].append({
			"name": doc.work_hours[i].get("name"),
			"day": doc.work_hours[i].get("day"),
			"work_hour_type": doc.work_hours[i].get("work_hour_type"),
			"start_time":doc.work_hours[i].get("start_time"),
			"time_type": doc.work_hours[i].get("time_type"),
			"work_hours": doc.work_hours[i].get("work_hours"),
			"end_time": doc.work_hours[i].get("end_time"),
			"has_start_time": doc.work_hours[i].get("has_start_time"),
			})
		return data
	return ""


	#custom method assigned role inside Role doctype
@frappe.whitelist()
def add_employee_in_role_users():
	check = frappe.get_all('User Roles',
			filters = [
						["company","=", frappe.defaults.get_user_default("Company")],
						['role_name',  '=', 'Admin'],
						['Employee Staff', 'employee', '=', 'HR-EMP-00051'],
					],
					fields = ["name"]
					)
	return check

	# if not check:
	# 	doc = frappe.get_doc("User Roles", 'Admin' )
	# 	if doc:
	# 		doc.append("user_staff",{
	# 		"employee":'HR-EMP-00051',
	# 		})
	# 		doc.save(ignore_permissions=True)
	# 		frappe.db.commit()
	# 		return doc.name



	#custom method Test method



@frappe.whitelist()
def test():
	d =  frappe.db.get_value("Employee Staff", 
        {
            "parent": "TM000981",
            "parentfield": "user_staff",
            "parenttype": "HRMS Teams",
            "employee": "HR-EMP-00002",
        }, "name")
	if d:
		frappe.msgprint("Found")
	else:
		frappe.msgprint(" Not Found ")
		doc = frappe.get_doc("HRMS Teams",'TM000981')
		if doc:
			doc.append("user_staff",
            {
                "parent": "TM000981",
                "parentfield": "user_staff",
                "parenttype": "HRMS Teams",
                "employee": "HR-EMP-00002",
            }
            )
			doc.save()
			frappe.db.commit()
			frappe.msgprint("Team Saved in HRMS Team")
		else:
			frappe.msgprint("Team Not Found ")

@frappe.whitelist()
def username_exists(username=None):
 	return frappe.db.get_value("User", {"username": username}) 

@frappe.whitelist()
def random_username(name=None):
	username = ""
	l = name.split()
	username += l[0][0].upper()
	username+=l[1][0].upper()
	
	# 2. Adding special character ( . , _ or -)
	import random
	choice = random.choices(".-_", k=1)
	username += choice[0]
	
	# 3. Atleast three digits : The 3 digits chosen ( will be added after lowecase letters)
	digits_chosen = random.choices("0123456789",k=3) 
	
	# 4. Lowercase letters ( 3 )
	remaining = l[0][1:] + l[1][1:]
	letters_chosen = random.choices(remaining,k=3)
	
	# 5. Include the three lower and then three digits
	username = username+  letters_chosen[0] + letters_chosen[1] + letters_chosen[2]
	username = username + digits_chosen[0] + digits_chosen[1] + digits_chosen[2]
	
	#print("The Final Username Generated is: ", username)
	return username

@frappe.whitelist()
def checking_user_id(name=None,user_id=None, company=None):
	#frappe.msgprint(name + ' '+ user_id)
	doc = frappe.get_doc("Employee",name)
	doc.company = company
	doc.user_id = user_id
	doc.prefered_email = user_id
	doc.create_user_permission = 0
	doc.flags.ignore_permissions = True
	doc.save()
	#frappe.msgprint(doc.user_id + name + ' '+ user_id + doc)
	frappe.db.commit()

@frappe.whitelist()
def create_employee_user(party_name, company):
	"""Create a system user for employee creation if not already exists"""
	result = frappe.db.get_value("Employee", {"name":party_name}, ["name","primary_email","first_name","gender"],as_dict=1)		
	if not frappe.db.exists("User", result.primary_email):
		username = ""
		name = result.first_name
		l = name.split()
		if (len(l) < 2):
			name = result.first_name + ' ' + str(1)
			l = name.split()
		user_exists = True
		# 1. First two uppercase letter
		
		username += l[0] + l[1]
		if username_exists(username):
			user_exists = True
			print('Yes')
			print(username)
			array = [".","-","_"]		
			for i in range(len(array)):
				username = ""      			
				username += l[0] + array[i] + l[1]     			
				if username_exists(username):
					user_exists = True
					print('Yes' + str(i))
					print(username)         
				else:
					print('No' + str(i))
					user_exists = False
					break   
			while user_exists:
				username = ''
				username = random_username(name)
				if username_exists(username):
					print(username)
					user_exists = True
				else:
					user_exists = False          
		else: 
			user_exists = False
			print('No')
		print(username)
		#return     		
		#frappe.msgprint(self.primary_email +  self.name)			
		emp_user = frappe.get_doc({
			'doctype':'User',
			'first_name': l[0],
			'last_name': l[1],
			'username': username,
			'email': result.primary_email,
			'new_password':'test_123',
			'gender': result.gender,
			'send_welcome_email':0,
   			'backoffice_login': 0,			
			'company':company,
			'user_type': 'System User'
			})
		emp_user.flags.ignore_permissions = True
		emp_user.add_roles("System Manager")
		# emp_user.add_roles("AQA Department")
		# emp_user.add_roles("Faculty Department")
		# emp_user.add_roles("Marketing Manager")
		# emp_user.add_roles("Marketing Agent")
		# emp_user.add_roles("Registry Department")	
		emp_user.add_roles("HR User")
		emp_user.add_roles("HRMS Manager")
		emp_user.add_roles("HR Manager")
		emp_user.add_roles("HRMS Admin")
		emp_user.add_roles("HRMS Supervisor")	  	 
		emp_user.save()
		frappe.db.commit()
		update_password_link = emp_user.reset_password()
		#frappe.msgprint(result.primary_email +  result.name)	
		checking_user_id(result.name, result.primary_email, company)
		#frappe.db.sql("""update `tabEmployee` set user_id = '{}' where name = '{}' """.format(self.primary_email, self.name),as_dict=True)    
		#check = frappe.db.sql("update `tabEmployee` set user_id = 'owais.zafar@contentcreation.com.my' where name = 'HR-EMP-00086' ",as_dict=True)   
		#frappe.db.commit()
		# doc = frappe.get_doc("Employee",self.name)
		# doc.user_id = self.primary_email
		# doc.save(ignore_permissions = True)
		# frappe.db.commit()
		#frappe.db.set_value("Employee", self.name, "user_id", self.primary_email)
		#frappe.db.sql("""update `tabEmployee` set user_id = %s where name = %s""",(self.primary_email, self.name))	

# @frappe.whitelist()
# def add_role_in_users_roles(role_list = ["Admin"], employee = "HR-EMP-00051" , company = "Limkokwing University Creative Technology"):
# 	if role_list and employee and company:
# 		for i in role_list:
# 			check = frappe.get_all('User Roles',
# 					filters = [
# 								["company","=", frappe.defaults.get_user_default("Company")],
# 								['role_name',  '=', i],
# 								['Employee Staff', 'employee', '=', 'HR-EMP-00051'],
# 							],
# 							fields = ["name"]
# 							)
# 			# return check

# 			if not check:
# 				doc = frappe.get_doc("User Roles", i )
# 				if doc:
# 					doc.append("user_staff",{
# 					"employee":'HR-EMP-00051',
# 					})
# 					doc.save(ignore_permissions=True)
# 					frappe.db.commit()
# 					return doc.name












	# for i in 
	# doc =  frappe.get_doc("HRMS Teams",team_id)
	# if doc:
	# 	doc.department = ""
	# 	doc.save()
	# 	frappe.db.commit()
	# 	frappe.msgprint("Record Updated in Team ", team_id)
	# else:
	# 	frappe.msgprint("Record Not Updated in Team ", team_id)




# @frappe.whitelist()
# def remove_user_role(id = None):
# 	delete = frappe.db.delete("Employee Staff", { "name": id})








@frappe.whitelist()
def create_advancement_record(self , method):
	from faculty.faculty_utils import get_company
	# company = get_company().get("company")		
	if self.job_title and self.party_name:
		a = frappe.db.get_value("HRMS Advancement", {'employee_id':self.party_name},["name"])				
		job = frappe.get_doc("Job Position", self.job_title)
		skill = job.get("skills")
		if a:
			previous_job = frappe.db.get_value("HRMS Advancement", {'name':self.party_name},["job_opening"])      
			if self.job_title !=  previous_job:
				doc = frappe.get_doc("HRMS Advancement",a)
				doc.employee_id = self.party_name
				doc.job_opening = self.job_title
				doc.job_related_skills = ''
				for b in skill:
					doc.append("job_related_skills",{
						"skill_name" : b.get("skill_name"),
						"supervisor_assessment" : 0,
						"self_staff_assessment" : 0
						})    
				# doc.company = self.company
				doc.index_ratio = int(50)
				doc.index_status = "Low Index"
				doc.average_status = "Execllent"
				doc.save()
				frappe.db.commit()       
			
		else:
			print("")
			new_doc = frappe.new_doc("HRMS Advancement")
			new_doc.job_opening = self.job_title
			new_doc.employee_id = self.party_name
			new_doc.company = self.company
			for b in skill:
				new_doc.append("job_related_skills",{
					"skill_name" : b.get("skill_name"),
					"supervisor_assessment" : 0,
					"self_staff_assessment" : 0
					})
			new_doc.insert()
			frappe.db.commit()
			#creating_employees_leaves_data(self.party_name)
		# self.add_employee_in_job_position()
#custom method assigned team inside hrms team doctype


