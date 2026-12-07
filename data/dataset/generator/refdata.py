"""Static reference lists: names, cities, hospitals, procedures, conditions."""

MALE = ["Aarav", "Aditya", "Arjun", "Rohan", "Vikram", "Rahul", "Karan", "Siddharth", "Nikhil", "Amit",
        "Sameer", "Varun", "Ankit", "Manish", "Pranav", "Harsh", "Kunal", "Abhishek", "Yash", "Ishaan",
        "Rajesh", "Suresh", "Mahesh", "Ganesh", "Deepak", "Vivek", "Gaurav", "Saurabh", "Tushar", "Omkar",
        "Akash", "Arnav", "Dhruv", "Kabir", "Reyansh", "Vihaan", "Ayaan", "Atharv", "Shaurya", "Krishna",
        "Imran", "Faisal", "Joseph", "Thomas", "Gurpreet", "Harjeet", "Anand", "Balaji", "Karthik", "Srinivas",
        "Venkat", "Raghav", "Naveen", "Prakash", "Sunil", "Manoj", "Ritesh", "Hemant", "Lokesh", "Tarun"]
FEMALE = ["Neha", "Priya", "Ananya", "Kavya", "Diya", "Isha", "Sneha", "Pooja", "Riya", "Shreya",
          "Aditi", "Meera", "Nisha", "Swati", "Pallavi", "Shruti", "Divya", "Anjali", "Tanvi", "Sakshi",
          "Lakshmi", "Deepa", "Rekha", "Sunita", "Kavita", "Asha", "Geeta", "Radha", "Uma", "Jyoti",
          "Aanya", "Myra", "Saanvi", "Aadhya", "Kiara", "Navya", "Pari", "Anika", "Avni", "Ira",
          "Fatima", "Ayesha", "Mary", "Sara", "Harleen", "Simran", "Bhavana", "Revathi", "Sowmya", "Keerthi",
          "Madhuri", "Rashmi", "Vandana", "Archana", "Komal", "Payal", "Megha", "Ritu", "Nandini", "Gayatri"]
SURNAMES = ["Kulkarni", "Nair", "Sharma", "Verma", "Patil", "Deshpande", "Joshi", "Iyer", "Menon", "Reddy",
            "Rao", "Gupta", "Agarwal", "Mehta", "Shah", "Desai", "Kapoor", "Malhotra", "Chopra", "Singh",
            "Gill", "Sandhu", "Banerjee", "Chatterjee", "Mukherjee", "Das", "Bose", "Ghosh", "Pillai", "Kurup",
            "Naidu", "Choudhary", "Yadav", "Mishra", "Tiwari", "Pandey", "Dubey", "Saxena", "Srivastava", "Bhat",
            "Hegde", "Shetty", "Kamath", "Pawar", "Jadhav", "Gaikwad", "Shinde", "Thakur", "Rathore", "Chauhan",
            "Khan", "Sheikh", "Fernandes", "D'Souza", "Thomas", "Varghese", "Krishnan", "Subramanian", "Raman", "Bhatt"]

# city, state, pin_from, pin_to, cost factor vs Pune (for procedure medians), weight
CITIES = [
    ("Pune", "Maharashtra", 411001, 411062, 1.00, 14),
    ("Mumbai", "Maharashtra", 400001, 400104, 1.25, 14),
    ("Delhi", "Delhi", 110001, 110096, 1.20, 12),
    ("Bengaluru", "Karnataka", 560001, 560103, 1.15, 12),
    ("Chennai", "Tamil Nadu", 600001, 600119, 1.05, 8),
    ("Hyderabad", "Telangana", 500001, 500098, 1.05, 8),
    ("Kolkata", "West Bengal", 700001, 700156, 1.00, 6),
    ("Ahmedabad", "Gujarat", 380001, 380061, 0.95, 5),
    ("Jaipur", "Rajasthan", 302001, 302039, 0.90, 4),
    ("Jodhpur", "Rajasthan", 342001, 342037, 0.80, 2),
    ("Lucknow", "Uttar Pradesh", 226001, 226031, 0.90, 3),
    ("Kochi", "Kerala", 682001, 682041, 0.95, 3),
    ("Chandigarh", "Chandigarh", 160001, 160036, 1.00, 2),
    ("Indore", "Madhya Pradesh", 452001, 452020, 0.85, 2),
    ("Nagpur", "Maharashtra", 440001, 440037, 0.85, 2),
    ("Bhubaneswar", "Odisha", 751001, 751031, 0.80, 1),
    ("Guwahati", "Assam", 781001, 781040, 0.85, 1),
    ("Coimbatore", "Tamil Nadu", 641001, 641050, 0.85, 1),
    ("Surat", "Gujarat", 395001, 395023, 0.90, 1),
    ("Dehradun", "Uttarakhand", 248001, 248016, 0.85, 1),
]

HOSPITAL_WORDS_A = ["Sunrise", "Lotus", "Apex", "Lifeline", "Sanjeevani", "Harmony", "Silverline", "Green Valley",
                    "Unity", "Northstar", "Riverbend", "Crescent", "Evergreen", "Shanti", "Aarogya", "Medilink",
                    "Starlight", "Orchid", "Pinnacle", "CityCare"]
HOSPITAL_WORDS_B = ["Care Hospital", "Multispeciality Hospital", "Medical Centre", "General Hospital",
                    "Heart and Ortho Institute", "Superspeciality Hospital", "Nursing Home", "Health City"]

# code, display name, cause, Pune median INR, typical room days, related declared conditions
PROCEDURES = [
    ("APPENDECTOMY", "Appendix removal (appendectomy)", "ILLNESS", 95000, 3, []),
    ("LAP_CHOLECYSTECTOMY", "Laparoscopic gallbladder removal", "ILLNESS", 120000, 3, []),
    ("CATARACT_SURGERY", "Cataract surgery", "ILLNESS", 45000, 1, []),
    ("TOTAL_KNEE_REPLACEMENT", "Total knee replacement", "ILLNESS", 280000, 5, ["OSTEOARTHRITIS_KNEE"]),
    ("CORONARY_ANGIOPLASTY", "Coronary angioplasty", "ILLNESS", 320000, 4, ["HEART_DISEASE", "HYPERTENSION", "HIGH_CHOLESTEROL"]),
    ("DENGUE_ADMISSION", "Dengue fever admission", "ILLNESS", 55000, 4, []),
    ("TYPHOID_ADMISSION", "Typhoid admission", "ILLNESS", 40000, 4, []),
    ("MALARIA_ADMISSION", "Malaria admission", "ILLNESS", 40000, 3, []),
    ("PNEUMONIA_ADMISSION", "Pneumonia admission", "ILLNESS", 80000, 5, ["ASTHMA"]),
    ("GASTROENTERITIS_ADMISSION", "Acute gastroenteritis admission", "ILLNESS", 35000, 2, []),
    ("HERNIA_REPAIR", "Hernia repair", "ILLNESS", 85000, 2, []),
    ("KIDNEY_STONE_URSL", "Kidney stone removal (URSL)", "ILLNESS", 90000, 2, ["KIDNEY_DISEASE"]),
    ("DIALYSIS_ADMISSION", "Dialysis admission", "ILLNESS", 60000, 3, ["KIDNEY_DISEASE", "DIABETES_TYPE2"]),
    ("CHEMOTHERAPY_ADMISSION", "Chemotherapy admission", "ILLNESS", 150000, 3, ["CANCER"]),
    ("DIABETES_COMPLICATION_ADMISSION", "Diabetic complication admission", "ILLNESS", 70000, 4, ["DIABETES_TYPE2"]),
    ("HYPERTENSIVE_CRISIS_ADMISSION", "Hypertensive crisis admission", "ILLNESS", 65000, 3, ["HYPERTENSION"]),
    ("ASTHMA_EXACERBATION", "Severe asthma attack admission", "ILLNESS", 50000, 3, ["ASTHMA"]),
    ("THYROIDECTOMY", "Thyroid surgery (thyroidectomy)", "ILLNESS", 110000, 3, ["THYROID_DISORDER"]),
    ("TONSILLECTOMY", "Tonsil removal", "ILLNESS", 55000, 2, []),
    ("SPINE_SURGERY", "Lumbar spine surgery", "ILLNESS", 350000, 6, []),
    ("FRACTURE_FIXATION", "Fracture fixation surgery", "ACCIDENT", 140000, 4, []),
    ("ROAD_ACCIDENT_TRAUMA", "Road accident trauma care", "ACCIDENT", 180000, 6, []),
    ("NORMAL_DELIVERY", "Normal delivery", "MATERNITY", 60000, 2, []),
    ("C_SECTION_DELIVERY", "Caesarean delivery", "MATERNITY", 110000, 4, []),
]

# code, label, serious(bool)
CONDITIONS = [
    ("HYPERTENSION", "Hypertension (high blood pressure)", False),
    ("DIABETES_TYPE2", "Type 2 diabetes", False),
    ("THYROID_DISORDER", "Thyroid disorder", False),
    ("ASTHMA", "Asthma", False),
    ("OSTEOARTHRITIS_KNEE", "Knee osteoarthritis", False),
    ("HIGH_CHOLESTEROL", "High cholesterol", False),
    ("PCOS", "Polycystic ovary syndrome", False),
    ("MIGRAINE", "Migraine", False),
    ("CANCER", "Cancer", True),
    ("HEART_DISEASE", "Heart disease", True),
    ("KIDNEY_DISEASE", "Kidney disease", True),
    ("HIV", "HIV", True),
]

CLAIM_DOC_TYPES = [
    ("HEALTH_CARD_OR_ID", "Health card or photo ID", "CASHLESS,REIMBURSEMENT", "AT_INTIMATION"),
    ("DOCTORS_ADVICE", "Doctor's advice for admission", "CASHLESS,REIMBURSEMENT", "AT_INTIMATION"),
    ("COST_ESTIMATE", "Hospital cost estimate", "CASHLESS", "AT_INTIMATION"),
    ("FINAL_BILL", "Final hospital bill with itemised breakup", "REIMBURSEMENT", "AT_INTIMATION"),
    ("DISCHARGE_SUMMARY", "Discharge summary", "CASHLESS,REIMBURSEMENT", "AFTER_DISCHARGE"),
]

NOMINEE_REL = ["SPOUSE", "FATHER", "MOTHER", "BROTHER", "SISTER", "SON", "DAUGHTER"]
