import json
import pandas as pd
from helper_functions import *
from summary_generator import DataSummaryGenerator

data = read_json_file("raw/tables.json")

tables = {}
for table in data:
    if table["type"] == "table":
        tables[table["name"]] = table["data"]

programs = tables["Programs"]
program_year = tables["ProgramYear"]
program_intakes = tables["Program_Intakes"]
program_specializations = tables["Program_Specialization"]
schools = tables["Schools"]


year_id_mapping = {}
for year in program_year:
    year_id_mapping[year["year_id"]] = year["program_year"]

program_year_mapping = {}
for program in program_year:
    program_year_mapping[program["program_id"]] = program["program_year"]


# How many intakes per program
program_intakes_mapping = {}
for program in program_intakes:
    if program["program_id"] in program_intakes_mapping:
        program_intakes_mapping[program["program_id"]].append(program["program_intake"])
    else:
        program_intakes_mapping[program["program_id"]] = [program["program_intake"]]

# mappings for each program_id with it's schools_id
program_school_mapping = {}
for program in programs:
    program_school_mapping[program["program_id"]] = program["school_id"]

# mapping for schhol_id with it's name, description and rank
school_name_mapping = {}
for school in schools:
    school_name_mapping[school["school_id"]] = [
        school["name"],
        school["description_en"],
        school["rank"],
    ]

# mapping for program_id and it's name
program_name_mapping = {}
for program in programs:
    program_name_mapping[program["program_id"]] = program["program_name"]

# create mapping for each program_id with it's description
program_description_mapping = {}
for program in programs:
    program_description_mapping[program["program_id"]] = program["overview_en"]


program_ids = {program["program_id"] for program in programs}

data = []
for program_id in program_ids:

    program_intakes_temp = []  # Storing all intakes for a program
    program_specializations_temp = []  # Storing all specializations for a program

    dummy_dict = {}  # The smallest unit of data that will be appended to the data list
    dummy_dict["program"] = program_name_mapping[program_id]  # Get the program name
    dummy_dict["program_description"] = program_description_mapping[
        program_id
    ]  # Get the program description

    school_id = program_school_mapping[
        program_id
    ]  # Get the school id associated with the program
    dummy_dict["school"] = school_name_mapping[school_id][0]  # Get the school name
    dummy_dict["rank"] = school_name_mapping[school_id][2]  # Get the school rank
    for program_intake in program_intakes:
        if program_intake["program_id"] == program_id:
            program_intakes_temp.append(program_intake)

            # Remove unwanted keys
            keys_to_exclude = {"program_id", "intake_id", "year_id"}
            filtered_intake = {
                k: v for k, v in program_intake.items() if k not in keys_to_exclude
            }

            year_key = f"year_{year_id_mapping[program_intake['year_id']]}"
            if year_key in dummy_dict:
                dummy_dict[f"{year_key}"].append(filtered_intake)
            else:
                dummy_dict[f"{year_key}"] = [filtered_intake]

    for program_specialization in program_specializations:
        if program_specialization["program_id"] == program_id:
            program_specializations_temp.append(program_specialization)

            # Remove unwanted keys
            keys_to_exclude = {
                "program_id",
                "specialization_id",
                "year_id",
                "live_in_eu",
                "not_live_in_eu",
                "price",
            }
            filtered_specialization = {
                k: v
                for k, v in program_specialization.items()
                if k not in keys_to_exclude
            }

            year_key = f"year_{year_id_mapping[program_specialization['year_id']]}"
            if year_key in dummy_dict:
                dummy_dict[f"{year_key}"].append(filtered_specialization)

    data.append(dummy_dict)

# Write data.json
with open("processed/data.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=4, ensure_ascii=False)


# Apply specializations extraction
data = add_specializations_and_prices(data)


with open(
    "processed/data_with_specializations_and_prices.json", "w", encoding="utf-8"
) as f:
    json.dump(data, f, indent=4, ensure_ascii=False)


programs = pd.read_csv("raw/programs.csv")


# Replace all columns names spaces with underscores and lowercase them
programs.columns = programs.columns.str.replace(" ", "_")
programs.columns = programs.columns.str.lower()

# Apply to specific columns
programs["field"] = programs["field"].apply(remove_emojis)
programs["grande_ecole_or_ecole_spécialisée"] = programs[
    "grande_ecole_or_ecole_spécialisée"
].apply(remove_emojis)


# extract all unique school names from the programs DataFrame
programs["school_name"]
# Extract csv school names
# change all EBS European Business School (GA ÉDUCATION) to European Business School
programs["school_name"] = programs["school_name"].replace(
    "EBS European Business School (GA ÉDUCATION)",
    "European Business School (GA ÉDUCATION)",
)
programs["school_name"] = programs["school_name"].replace(
    "ESILV (Léonard de Vinci)", "ESILV"
)

csv_schools = programs["school_name"].unique().tolist()
# make all school names lowercase and strip spaces
csv_schools = [school.strip() for school in csv_schools]
# make all school names lowercase and strip spaces in programs csv
programs["school_name"] = programs["school_name"].str.strip()

data_entry_schools = [item["school"].strip() for item in data]


data_with_school_type = {}
for csv_school in csv_schools:
    # print(csv_school)
    match = False
    for data_entry_school in data_entry_schools:
        score = simple_fuzzy_match(csv_school, data_entry_school)
        if score == 1:  # If the match is good enough
            match = True
            filtered_programs = programs[programs["school_name"] == csv_school]
            dummy = {
                f"{data_entry_school}": {
                    "school_type": filtered_programs[
                        "grande_ecole_or_ecole_spécialisée"
                    ].values[0],
                    "field": filtered_programs["field"].values[0],
                }
            }
            data_with_school_type.update(dummy)
            break

    if not match:
        print(f"no match found for csv school {csv_school}")

with open(
    "mappings/school_type_and_field_updated.json", "w", encoding="utf-8"
) as f:
    json.dump(data_with_school_type, f, ensure_ascii=False, indent=4)


# add for each index of the list data the school type and field according to the school name
for item in data:
    school_name = item["school"].strip()  # Get the school name and strip spaces
    if school_name in data_with_school_type:
        item["school_type"] = data_with_school_type[school_name]["school_type"].strip()
        item["field"] = data_with_school_type[school_name]["field"].strip()
        continue
    else:
        print(f"no match found for {school_name}")
        item["school_type"] = None
        item["field"] = None


with open(
    "processed/data_with_specializations_and_prices.json", "w", encoding="utf-8"
) as f:
    json.dump(data, f, ensure_ascii=False, indent=4)

programs_list = []
for entity in data:
    programs_list.append(entity["program"].strip().lower())
with open("mappings/programs.json", "w") as f:
    json.dump(list(programs_list), f, indent=4, ensure_ascii=False)


classified_programs = {program: classify_program(program) for program in programs_list}

with open("mappings/classification.json", "w", encoding="utf-8") as f:
    json.dump(classified_programs, f, ensure_ascii=False, indent=4)

# Add a program_type filed to the data and fill it from the classified_programs
for entity in data:
    program_name = entity["program"].strip().lower()
    # Check if the program name exists in classified_programs
    if program_name in classified_programs:
        program_type = classified_programs[program_name]
        entity["program_type"] = program_type
    else:
        entity["program_type"] = ""


# For each entity in data look for entity['program_type'] == 'MBA'
# Then look for entity['school_type'] if school_type is ecole specialise then program_type = 'mastere'
for entity in data:
    if entity["program_type"] == "MBA":
        if entity["school_type"] == "Ecole Spécialisée":
            entity["program_type"] = "less selective master"

# for any less selective master in grande ecole turn it into Master
for entity in data:
    if entity["program_type"] == "less selective master":
        if entity["school_type"] == "Grande Ecole":
            entity["program_type"] = "Master"

for entity in data:
    if entity["program_type"] == "Master":
        if entity["school_type"] == "Ecole Spécialisée":
            entity["program_type"] = "less selective master"

with open("processed/data_with_program_type.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=4)


# Method 1: File-based
generator = DataSummaryGenerator(data = data)
summary = generator.generate_complete_summary()