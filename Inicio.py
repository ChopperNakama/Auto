import csv
def leer_datos(ruta:str)-> list:
    with open(ruta) as f:
        return(list(csv.reader(f)))
