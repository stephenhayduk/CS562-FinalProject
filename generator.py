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

    mf_struct = {{}}

        # scan 0
        for row in cur:
            key = tuple(row[attribute] for attribute in V)
            if key not in mf_struct:
                # mf_struct[key] = {{
                #     'cust': key,
                #     'sum_1_quant': 0,
                #     'sum_2_quant': 0
                # }}

                mf_struct[key] = {{attribute: row[attribute] for attribute in V}}
                
                for aggregate in F:
                    split_aggregate = aggregate.split("_")
                    agg_function = split_aggregate[0]
                    agg_number = split_aggregate[1]
                    agg_attribute = split_aggregate[2]
                    
                    if agg_function == "sum":
                        value[aggregate] = 0
                    elif agg_function == "count":
                        value[aggregate] = 0
                    elif agg_function == "avg":
                        value[aggregate] = {{'sum': 0, 'count': 0, 'avg': 0}}
                    elif agg_function == "min":
                        value[aggregate] = float("inf")
                    elif agg_function == "max":
                        value[aggregate] = float("-inf")
                
                mf_struct[key] = value

        # scan 1 --> scan n + 1
        for i in range(1, n + 1):
            # cur.execute("SELECT * FROM sales")
            # for row in cur:
            #     key = row['cust']
            #     if row['state'] == 'NY':
            #         mf_struct[key]['sum_2_quant'] += row['quant']

            # cur.execute("SELECT * FROM sales")
            # for row in cur:
            #     key = row['cust']
            #     if row['state'] == 'NJ':
            #         mf_struct[key]['sum_2_quant'] += row['quant']

            cur.execute("SELECT * FROM sales")
            predicate = sigma[i]
            split_predicate = predicate.split(" ")
            half_predicate = split_predicate[0]
            split_half_predicate = half_predicate.split(".")
            pred_attribute = split_half_predicate[1]
            pred_condition = split_predicate[2]
            
            for row in cur:
                key = tuple(row[attribute] for attribute in V)
                
                if row[pred_attribute] == pred_condition:
                    for aggregate in F:
                        split_aggregate = aggregate.split("_")
                        agg_function = split_aggregate[0]
                        agg_number = int(split_aggregate[1])
                        agg_attribute = split_aggregate[2]
                        
                        if agg_number == i:
                            if agg_function == "sum":
                                mf_struct[key][aggregate] += int(row[agg_attribute])
                            elif agg_function == "count":
                                mf_struct[key][aggregate] += 1
                            elif agg_function == "avg":
                                orig_aggregate = mf_struct[key][aggregate]
                                updated_sum = orig_aggregate['sum'] + int(row[agg_attribute])
                                updated_count = orig_aggregate['count'] + 1
                                mf_struct[key][aggregate] = {{'sum': updated_sum, 'count': updated_count, 'avg': updated_sum / updated_count}}
                            elif agg_function == "min":
                                orig_aggregate = mf_struct[key][aggregate]
                                mf_struct[key][aggregate] = min(orig_aggregate, int(row[agg_attribute]))
                            elif agg_function == "max":
                                orig_aggregate = mf_struct[key][aggregate]
                                mf_struct[key][aggregate] = max(orig_aggregate, int(row[agg_attribute]))

        # Having condition

        output = []

        # Store G in a string, then replace all of the hard coded values with the actual values from the function
        if G:
            condition = G

            for aggregate in F:
                split_aggregate = aggregate.split("_")
                agg_function = split_aggregate[0]
                agg_number = int(split_aggregate[1])
                agg_attribute = split_aggregate[2]

                if agg_function == "sum":
                    condition = condition.replace(aggregate, f'value["{aggregate}"]')
                elif agg_function == "count":
                    condition = condition.replace(aggregate, f'value["{aggregate}"]')
                elif agg_function == "avg":
                    condition = condition.replace(aggregate, f'value["{aggregate}"]["avg"]')
                elif agg_function == "min":
                    condition = condition.replace(aggregate, f'value["{aggregate}"]')
                elif agg_function == "max":
                    condition = condition.replace(aggregate, f'value["{aggregate}"]')
        else:
            condition = None

        if condition is None:
            for key, value in mf_struct.items():
                output.append(value)
        else:
            for key, value in mf_struct.items():
                if eval(condition):
                    output.append(value)
                    
    """

def main():
    """
    This is the generator code. It should take in the MF structure and generate the code
    needed to run the query. That generated code should be saved to a 
    file (e.g. _generated.py) and then run.
    """

    s = ""
    n = ""
    sigma = ""
    v = ""
    f = ""
    g = ""
    input_file = ""

    #Start by getting filename or input variables from user
    input_file = input("Enter the name of the desired file or enter ManualInput if you want to type your inputs")

    if (input_file == ""):
        raise ValueError("Error: must enter some sort of input")
    elif (input_file == "ManualInput"):
        s = input("Type all select attributes comma separated")
        n = input("Type all grouping variables comma separated")
        sigma = input("Type all having variables comma separated")
        v = input("Type all groupingAttributes comma separated")
        f = input("Type all aggregates comma separated")
        g = input("Type all operators comma separated")
    else:
        with open(input_file, "r") as file:
            counter = 0
            line = file.readline(counter)
            while(line != ""):
                line = file.readline(counter)
                if (line == "SELECT ATTRIBUTES(S):"):
                    counter += 1
                    s = file.readline(counter)
                    counter += 1
                elif (line == "NUMBER OF GROUPING VARIABLES(n):"):
                    counter += 1
                    n = file.readline(counter)
                    counter += 1
                elif (line == "GROUPING ATTRIBUTES(V):"):
                    counter += 1
                    v = file.readline(counter)
                    counter += 1
                elif (line == "F-VECT([F]):"):
                    counter += 1
                    f = file.readline(counter)
                    counter += 1
                elif (line == "SELECT CONDITION-VECT([σ])"):
                    counter += 1
                    sigma = file.readline(counter)
                    counter += 1
                elif (line == "HAVING CONDITION(G):"):
                    counter += 1
                    g = file.readline(counter)
                    counter += 1
                else:
                    sigma = sigma + ', ' + file.readline(counter)
    
    if (n == 0):
        body = Query(s, v, f, sigma, g)
    else:
        body = mfQuery(s, n, v, f, sigma, g)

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
