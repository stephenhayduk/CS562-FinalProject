import subprocess

def mfQuery(S, n, V, F, sigma, G):
    return f"""

    # Phi Expression: 
    # 1. S - projected columns / expressions 
        # cust, count_1_quant, sum_2_quant, max_3_quant 

    # 2. n - number of grouping variables 
        # 3 
    
    # 3. V - grouping attributes 
        # cust 
    
    # 4. F-VECT - vector of aggregate functions 
        # count_1_quant, sum_2_quant, max_3_quant 
    
    # 5. PRED-LIST - list of predicates for grouping var's 
        # 1.state = 'NY'; 2.state = 'NJ'; 3.state = 'CT' 
    
    # 6. HAVING 
        # NONE 

    S = {S}
    n = {n}
    V = {V}
    F = {F}
    sigma = {sigma}
    G = "{G}"

    mf_struct = {{}}

    # scan 0
    for row in cur:
        group = tuple(row[attribute] for attribute in V)
        if group not in mf_struct:

            group_data = {{attribute: row[attribute] for attribute in V}}
            
            for aggregate in F:
                split_aggregate = aggregate.split("_")
                agg_number = int(split_aggregate[0])
                agg_function = split_aggregate[1]
                agg_attribute = split_aggregate[2]
                
                if agg_function == "sum":
                    group_data[aggregate] = 0
                elif agg_function == "count":
                    group_data[aggregate] = 0
                elif agg_function == "avg":
                    group_data[aggregate] = {{'sum': 0, 'count': 0, 'avg': 0}}
                elif agg_function == "min":
                    group_data[aggregate] = float("inf")
                elif agg_function == "max":
                    group_data[aggregate] = float("-inf")
            
            mf_struct[group] = group_data

    # scan 1 --> scan n + 1
    for i in range(1, n + 1):

        # reload cur with all the rows from the database

        cur.execute("SELECT * FROM sales")

        # Access the predicate for the specific grouping variable being worked on
        
        if not sigma:
            predicate = ""
        else:
            predicate = sigma[i]
            predicate = predicate.replace(str(i) + ".", "")

            # Create a list of all the possible attributes in the sales table in order to replace the hard coded values in the predicate string with the actual values

            attribute_list = ["cust", "prod", "day", "month", "year", "state", "quant", "date"]

            # Replace hard coded attributes with the actual attribute values for the corresponding rows for the predicate

            for attribute in attribute_list:
                predicate = predicate.replace(attribute, 'row["' + attribute + '"]')

            predicate = predicate.replace(" = ", " == ")

            # Iterate over the aggregate functions and update the ones that evaluate as true through the predicate 

        for row in cur:
            if predicate == "":
                group = tuple(row[attribute] for attribute in V)
                for aggregate in F:
                    split_aggregate = aggregate.split("_")
                    agg_number = int(split_aggregate[0])
                    agg_function = split_aggregate[1]
                    agg_attribute = split_aggregate[2]
                    
                    if agg_number == i:
                        if agg_function == "sum":
                            mf_struct[group][aggregate] += int(row[agg_attribute])
                        elif agg_function == "count":
                            mf_struct[group][aggregate] += 1
                        elif agg_function == "avg":
                            orig_aggregate = mf_struct[group][aggregate]
                            updated_sum = orig_aggregate['sum'] + int(row[agg_attribute])
                            updated_count = orig_aggregate['count'] + 1
                            mf_struct[group][aggregate] = {{'sum': updated_sum, 'count': updated_count, 'avg': updated_sum / updated_count}}
                        elif agg_function == "min":
                            orig_aggregate = mf_struct[group][aggregate]
                            mf_struct[group][aggregate] = min(orig_aggregate, int(row[agg_attribute]))
                        elif agg_function == "max":
                            orig_aggregate = mf_struct[group][aggregate]
                            mf_struct[group][aggregate] = max(orig_aggregate, int(row[agg_attribute]))
            else:
                if eval(predicate):
                    group = tuple(row[attribute] for attribute in V)
                    for aggregate in F:
                        split_aggregate = aggregate.split("_")
                        agg_number = int(split_aggregate[0])
                        agg_function = split_aggregate[1]
                        agg_attribute = split_aggregate[2]
                        
                        if agg_number == i:
                            if agg_function == "sum":
                                mf_struct[group][aggregate] += int(row[agg_attribute])
                            elif agg_function == "count":
                                mf_struct[group][aggregate] += 1
                            elif agg_function == "avg":
                                orig_aggregate = mf_struct[group][aggregate]
                                updated_sum = orig_aggregate['sum'] + int(row[agg_attribute])
                                updated_count = orig_aggregate['count'] + 1
                                mf_struct[group][aggregate] = {{'sum': updated_sum, 'count': updated_count, 'avg': updated_sum / updated_count}}
                            elif agg_function == "min":
                                orig_aggregate = mf_struct[group][aggregate]
                                mf_struct[group][aggregate] = min(orig_aggregate, int(row[agg_attribute]))
                            elif agg_function == "max":
                                orig_aggregate = mf_struct[group][aggregate]
                                mf_struct[group][aggregate] = max(orig_aggregate, int(row[agg_attribute]))

    # Having condition

    # Store G in a string, then replace all of the hard coded values with the actual values from the function
    if G:
        condition = G

        if condition.lower() == "none":
            condition = None
        else:
            # Similar logic to the predicate above, replace the hard coded values of the string with the actual values so the condition can be evaluated

            condition = condition.replace(" = ", " == ")

            for attribute in V:
                condition = condition.replace(attribute, 'group_data["' + attribute + '"]')

            for aggregate in F:
                split_aggregate = aggregate.split("_")
                agg_number = int(split_aggregate[0])
                agg_function = split_aggregate[1]
                agg_attribute = split_aggregate[2]

                if agg_function == "sum":
                    condition = condition.replace(aggregate, 'group_data["' + aggregate + '"]')
                elif agg_function == "count":
                    condition = condition.replace(aggregate, 'group_data["' + aggregate + '"]')
                elif agg_function == "avg":
                    condition = condition.replace(aggregate, 'group_data["' + aggregate + '"]["avg"]')
                elif agg_function == "min":
                    condition = condition.replace(aggregate, 'group_data["' + aggregate + '"]')
                elif agg_function == "max":
                    condition = condition.replace(aggregate, 'group_data["' + aggregate + '"]')
    else:
        condition = None

    if condition is None:
        for group, group_data in mf_struct.items():
            output = {{}}

            # Make sure that if avg is the aggregate it only returns avg instead of sum count and avg

            for attribute in S:
                if '_' in attribute and attribute.split("_")[1] == 'avg':
                    output[attribute] = group_data[attribute]["avg"]
                else:
                    output[attribute] = group_data[attribute]

            _global.append(output)
    else:
        for group, group_data in mf_struct.items():
            if eval(condition):
                output = {{}}

                # Make sure that if avg is the aggregate it only returns avg instead of sum count and avg

                for attribute in S:
                    if '_' in attribute and attribute.split('_')[1] == 'avg':
                        output[attribute] = group_data[attribute]["avg"]
                    else:
                        output[attribute] = group_data[attribute]
                _global.append(output)
                    
    """

def sqlQuery(S, V, F, sigma, G):
    return f"""

    # Phi Expression: 
    # 1. S - projected columns / expressions 
        # cust, count_1_quant, sum_2_quant, max_3_quant 

    # 2. V - grouping attributes 
        # cust 
    
    # 3. F-VECT - vector of aggregate functions 
        # count_1_quant, sum_2_quant, max_3_quant 
    
    # 4. PRED-LIST - list of predicates for grouping var's 
        # 1.state = 'NY'; 2.state = 'NJ'; 3.state = 'CT' 
    
    # 5. HAVING 
        # NONE 

    S = {S}
    V = {V}
    F = {F}
    sigma = {sigma}
    G = "{G}"

    mf_struct = {{}}

    # Initialize predicate string, then store the predicate inside the string

    predicate_string = ""
    
    for predicate in sigma.values():
        predicate_string += predicate

    # Create a list of all the possible attributes in the sales table in order to replace the hard coded values in the predicate string with the actual values

    attribute_list = ["cust", "prod", "day", "month", "year", "state", "quant", "date"]

    # Replace hard coded attributes with the actual attribute values for the corresponding rows

    for attribute in attribute_list:
        predicate_string = predicate_string.replace(attribute, 'row["' + attribute + '"]')

    predicate_string = predicate_string.replace(" = ", " == ")

    for row in cur:
        if predicate_string == "":
            group = tuple(row[attribute] for attribute in V)
            if group not in mf_struct:

                group_data = {{attribute: row[attribute] for attribute in V}}
                
                for aggregate in F:
                    split_aggregate = aggregate.split("_")
                    agg_function = split_aggregate[0]
                    agg_attribute = split_aggregate[1]
                    
                    if agg_function == "sum":
                        group_data[aggregate] = 0
                    elif agg_function == "count":
                        group_data[aggregate] = 0
                    elif agg_function == "avg":
                        group_data[aggregate] = {{'sum': 0, 'count': 0, 'avg': 0}}
                    elif agg_function == "min":
                        group_data[aggregate] = float("inf")
                    elif agg_function == "max":
                        group_data[aggregate] = float("-inf")
                
                mf_struct[group] = group_data

            # Update aggregates 
                
            for aggregate in F:
                split_aggregate = aggregate.split("_")
                agg_function = split_aggregate[0]
                agg_attribute = split_aggregate[1]
                
                if agg_function == "sum":
                    mf_struct[group][aggregate] += int(row[agg_attribute])
                elif agg_function == "count":
                    mf_struct[group][aggregate] += 1
                elif agg_function == "avg":
                    orig_aggregate = mf_struct[group][aggregate]
                    updated_sum = orig_aggregate['sum'] + int(row[agg_attribute])
                    updated_count = orig_aggregate['count'] + 1
                    mf_struct[group][aggregate] = {{'sum': updated_sum, 'count': updated_count, 'avg': updated_sum / updated_count}}
                elif agg_function == "min":
                    orig_aggregate = mf_struct[group][aggregate]
                    mf_struct[group][aggregate] = min(orig_aggregate, int(row[agg_attribute]))
                elif agg_function == "max":
                    orig_aggregate = mf_struct[group][aggregate]
                    mf_struct[group][aggregate] = max(orig_aggregate, int(row[agg_attribute]))
        else:

            # Evaluate the string and if the where condition is true add the key to the mf_struct

            if eval(predicate_string):
                group = tuple(row[attribute] for attribute in V)
                if group not in mf_struct:
                    # mf_struct[group] = {{
                    #     'cust': group,
                    #     'sum_quant': 0,
                    # }}

                    group_data = {{attribute: row[attribute] for attribute in V}}
                    
                    for aggregate in F:
                        split_aggregate = aggregate.split("_")
                        agg_function = split_aggregate[0]
                        agg_attribute = split_aggregate[1]
                        
                        if agg_function == "sum":
                            group_data[aggregate] = 0
                        elif agg_function == "count":
                            group_data[aggregate] = 0
                        elif agg_function == "avg":
                            group_data[aggregate] = {{'sum': 0, 'count': 0, 'avg': 0}}
                        elif agg_function == "min":
                            group_data[aggregate] = float("inf")
                        elif agg_function == "max":
                            group_data[aggregate] = float("-inf")
                    
                    mf_struct[group] = group_data
    
                # Update aggregates 
                
                for aggregate in F:
                    split_aggregate = aggregate.split("_")
                    agg_function = split_aggregate[0]
                    agg_attribute = split_aggregate[1]
                    
                    if agg_function == "sum":
                        mf_struct[group][aggregate] += int(row[agg_attribute])
                    elif agg_function == "count":
                        mf_struct[group][aggregate] += 1
                    elif agg_function == "avg":
                        orig_aggregate = mf_struct[group][aggregate]
                        updated_sum = orig_aggregate['sum'] + int(row[agg_attribute])
                        updated_count = orig_aggregate['count'] + 1
                        mf_struct[group][aggregate] = {{'sum': updated_sum, 'count': updated_count, 'avg': updated_sum / updated_count}}
                    elif agg_function == "min":
                        orig_aggregate = mf_struct[group][aggregate]
                        mf_struct[group][aggregate] = min(orig_aggregate, int(row[agg_attribute]))
                    elif agg_function == "max":
                        orig_aggregate = mf_struct[group][aggregate]
                        mf_struct[group][aggregate] = max(orig_aggregate, int(row[agg_attribute]))

    # Having condition

    # Store G in a string, then replace all of the hard coded values with the actual values from the function
    if G:
        condition = G

        if condition.lower() == "none":
            condition = None
        else:
            condition = condition.replace(" = ", " == ")

            for attribute in V:
                condition = condition.replace(attribute, 'group_data["' + attribute + '"]')

            for aggregate in F:
                split_aggregate = aggregate.split("_")
                agg_function = split_aggregate[0]
                agg_attribute = split_aggregate[1]

                if agg_function == "sum":
                    condition = condition.replace(aggregate, 'group_data["' + aggregate + '"]')
                elif agg_function == "count":
                    condition = condition.replace(aggregate, 'group_data["' + aggregate + '"]')
                elif agg_function == "avg":
                    condition = condition.replace(aggregate, 'group_data["' + aggregate + '"]["avg"]')
                elif agg_function == "min":
                    condition = condition.replace(aggregate, 'group_data["' + aggregate + '"]')
                elif agg_function == "max":
                    condition = condition.replace(aggregate, 'group_data["' + aggregate + '"]')
    else:
        condition = None

    if condition is None:
        for group, group_data in mf_struct.items():
            output = {{}}

            for attribute in S:
                if '_' in attribute and attribute.split("_")[0] == 'avg':
                    output[attribute] = group_data[attribute]["avg"]
                else:
                    output[attribute] = group_data[attribute]

            _global.append(output)
    else:
        for group, group_data in mf_struct.items():
            if eval(condition):
                output = {{}}

                for attribute in S:
                    if '_' in attribute and attribute.split('_')[0] == 'avg':
                        output[attribute] = group_data[attribute]["avg"]
                    else:
                        output[attribute] = group_data[attribute]
                _global.append(output)
                    
    """


def main():
    """
    This is the generator code. It should take in the MF structure and generate the code
    needed to run the query. That generated code should be saved to a 
    file (e.g. _generated.py) and then run.
    """

    S = []
    n = 0
    sigma = {}
    V = []
    F = []
    G = None
    input_file = ""

    #Start by getting filename or input variables from user
    input_file = input("Enter the name of the desired file or enter ManualInput if you want to type your inputs: ")

    if (input_file == ""):
        raise ValueError("Error: must enter some sort of input")
    elif (input_file == "ManualInput"):
        select = input("Type all select attributes (S) comma separated (no spaces): ")
        grouping_variables = input("Type all grouping variables (N) comma separated (no spaces): ")
        sigma_conditions = input("Type all conditions (sigma) comma separated: ")
        grouping_attributes = input("Type all groupingAttributes (V) comma separated (no spaces): ")
        aggregates = input("Type all aggregates (F) comma separated (no spaces): ")
        having_conditions = input("Type all operators (G) comma separated: ")

        S = [item.strip() for item in select.split(",")]
        n = int(grouping_variables)
        V = [attribute.strip() for attribute in grouping_attributes.split(",")]
        F = [aggregate.strip() for aggregate in aggregates.split(",")]
        
        split_sigma = sigma_conditions.split(",")
        j = 1
        for i in range(len(split_sigma)):
            sigma[j] = split_sigma[i].strip()
            j += 1

        G = having_conditions.strip()
    else:
        with open(input_file, "r") as file:
            counter = 0
            lines = [line.strip() for line in file if line.strip()]
            while counter < len(lines):
                if (lines[counter] == "SELECT ATTRIBUTE(S):"):
                    counter += 1
                    S = [item.strip() for item in lines[counter].split(",")]
                    counter += 1
                elif (lines[counter] == "NUMBER OF GROUPING VARIABLES(N):"):
                    counter += 1
                    n = int(lines[counter])
                    counter += 1
                elif (lines[counter] == "GROUPING ATTRIBUTES(V):"):
                    counter += 1
                    V = [attribute.strip() for attribute in lines[counter].split(",")]
                    counter += 1
                elif (lines[counter] == "F-VECT([F]):"):
                    counter += 1
                    F = [aggregate.strip() for aggregate in lines[counter].split(",")]
                    counter += 1
                elif (lines[counter] == "SELECT CONDITION-VECT([C]):"):
                    # Since select conditions are stored on separate lines rather than all being on one line, have to loop until the having condition is reached
                    counter += 1
                    i = 1
                    if lines[counter].lower() == "none":
                        counter += 1
                    else:
                        while (lines[counter] != "HAVING CONDITION(G):"):
                            sigma[i] = lines[counter].strip()
                            i += 1
                            counter += 1
                elif (lines[counter] == "HAVING CONDITION(G):"):
                    counter += 1
                    G = lines[counter].strip()
                    counter += 1
                else:
                    counter += 1

    if (n == 0):
        body = sqlQuery(S, V, F, sigma, G)
    else:
        body = mfQuery(S, n, V, F, sigma, G)

    body = f"""
    {body}
    """

    # Note: The f allows formatting with variables.
    #       Also, note the indentation is preserved.
    tmp = f"""
import os
import psycopg2
import psycopg2.extras
import tabulate
from dotenv import load_dotenv

# DO NOT EDIT THIS FILE, IT IS GENERATED BY generator.py

def query():
    load_dotenv()

    user = os.getenv('USER')
    password = os.getenv('PASSWORD')
    dbname = os.getenv('DBNAME')

    conn = psycopg2.connect("dbname="+dbname+" user="+user+" password="+password,
                            cursor_factory=psycopg2.extras.DictCursor)
    cur = conn.cursor()
    cur.execute("SELECT * FROM sales")
    
    _global = []
    {body}
    
    return tabulate.tabulate(_global,
                        headers="keys", tablefmt="psql")

def main():
    print(query())
    
if "__main__" == __name__:
    main()
    """

    # Write the generated code to a file
    open("_generated.py", "w").write(tmp)
    # Execute the generated code
    subprocess.run(["python", "_generated.py"])


if "__main__" == __name__:
    main()

