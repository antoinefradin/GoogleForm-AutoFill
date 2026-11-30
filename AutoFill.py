# Autofill Google Form
import requests
import time
import os
from dotenv import load_dotenv
from random import randint
import sys


load_dotenv()

# URL to the form you want to fill. formResponse should be used instead of viewform
url = os.getenv('url')


def get_values(course,promo,cursus,project):
    """It returns a dict of different form data to be submitted by send_form method."""

    if project=="Autre":
        values = {
            "entry.23904865" : os.getenv('name'),
            "entry.1480848492" : project,
            "entry.1770104696" : "**Ouvert aux projets customs ou à d'autres propositions**",
            "entry.1277129807" : promo,
            "entry.1677673843" : course,
            "entry.615985793" : "Oui - Yes",
            "entry.1027757300" : cursus,
            "entry.555479852" : "FR or EN", 
            #"entry.78623536" : "Non - No",
        }  
    else:
        values = {
            "entry.23904865" : os.getenv('name'),
            "entry.1480848492" : project,
            "entry.1770104696" : "✅ Beaucoup de disponibilités à partir de Décembre 2026 -- ✉️ "+str(os.getenv('mail')),
            "entry.1277129807" : promo,
            "entry.1677673843" : course,
            "entry.615985793" : "Oui - Yes",
            "entry.1027757300" : cursus,
            "entry.555479852" : "FR or EN", #"FR or EN", 
            #"entry.78623536" : "Non - No",
        }

    return values



def send_forms(url, values):
    """It takes google form url and the data which is a dict of key/value."""
    try:
        r = requests.post(url, data=values)
        print("\t\t",r,"\n")
        if r.status_code != 200:
            print(f"--> Stopping script due to {r.status_code} error.")
            print("\tStatus code:", r.status_code)
            print("\tReason:", r.reason)
            print("\tResponse body:", r.text)
            print("\tAllowed methods:", r.headers.get("Allow"))
            sys.exit(1)   # stops the script immediately

        time.sleep(randint(25,35))
    except requests.RequestException as e:
        print("Request error:", e)
        sys.exit(1)
        return None
    return r


# -----------------------------
# Settings 
# -----------------------------
send_de = True
send_mlops = True
send_ds = True
send_da = True
send_devops = True # New! 
send_pbnc = True # New!
send_prompt = True # New!
send_memoire = True # New!

promos = ["NOV26","DEC26","JAN27","FEV27","MAR27","AVR27","MAI27","JUN27"]

### TO DO ###
# 
# 1) Ajouter un comptage des projets déjà effectués 
#    Ajouter le nb dans la section commentaire 
#
# 2) Ajouter une candidature "EN Only"
#

# -----------------------------
# Send forms 
# -----------------------------
if send_de:
    for course in ['DE']:
        for promo in [p for p in promos if p not in ["NOV26","DEC26","JAN27","FEV27","MAR27","AVR27","MAI27","JUN27"]]:  # déjà envoyées
            for cursus in ['Bootcamp & Continu - Full-time & Part-time']:
                for project in ['Satisfaction client',
                                'Crypto / OPA',
                                'Job market',
                                'DST Airlines',
                                "Itinéraire de vacances",
                                "Autre"
                                ]:

                    final_data = get_values(course,promo,cursus,project)
                    
                    print(course,promo,cursus,"---",project)
                    r = send_forms(url, final_data)


if send_ds:
    for course in ['DS']:
        for promo in promos: 
            for cursus in ['Bootcamp & Continu - Full-time & Part-time']:
                for project in ["Système de recommendation de films",
                                "Prévision météo Australie",
                                'Classification de produits e-commerce Rakuten',
                                'Emission de CO2 par les véhicules',
                                'Supply Chain - Satisfaction des clients',
                                'Compagnon Immobilier',
                                'Analyse des tirs de joueurs NBA',
                                "Autre"
                                ]:

                    final_data = get_values(course,promo,cursus,project)
                    
                    print(course,promo,cursus,"---",project)
                    r = send_forms(url, final_data)

if send_mlops:
    for course in ['MLOps']:
        for promo in promos: 
            for cursus in ['Bootcamp & Continu - Full-time & Part-time']:
                for project in ["Système de recommendation de films",
                                "Prévision météo Australie",
                                'Classification de produits e-commerce Rakuten',
                                'Recommendation de musiques',
                                'Paris sportif',
                                "Accidents routiers en France", 
                                "Autre"
                                ]:

                    final_data = get_values(course,promo,cursus,project)
                    
                    print(course,promo,cursus,"---",project)
                    r = send_forms(url, final_data)


if send_da:
    for course in ['DA']:
        for promo in promos: 
            for cursus in ['Bootcamp & Continu - Full-time & Part-time']: 
                for project in ["Data job",
                                "Emission de CO2 par les véhicules",
                                "Analyse des tirs de joueurs NBA",
                                "Energie",
                                "World Happiness",
                                "Prédire le succès d\'une campagne de financement participatif",
                                "Mon Petit Gazon",
                                "Trafic cycliste à Paris",
                                "Temps de réponse des pompiers de Londres",
                                "Autre"
                                ]:

                    final_data = get_values(course,promo,cursus,project)
                    
                    print(course,promo,cursus,"---",project)
                    r = send_forms(url, final_data)

if send_devops:
    for course in ['DevOps']:
        for promo in promos: 
            for cursus in ['Bootcamp & Continu - Full-time & Part-time']: 
                for project in ["Autre"]:

                    final_data = get_values(course,promo,cursus,project)
                    
                    print(course,promo,cursus,"---",project)
                    r = send_forms(url, final_data)

if send_pbnc:
    for course in ['PBNC']:
        for promo in promos: 
            for cursus in ['Bootcamp & Continu - Full-time & Part-time']: 
                for project in ["Autre"]:

                    final_data = get_values(course,promo,cursus,project)
                    
                    print(course,promo,cursus,"---",project)
                    r = send_forms(url, final_data)

if send_prompt:
    for course in ['Prompt']:
        for promo in promos: 
            for cursus in ['Bootcamp & Continu - Full-time & Part-time']: 
                for project in ["Autre"]:

                    final_data = get_values(course,promo,cursus,project)
                    
                    print(course,promo,cursus,"---",project)
                    r = send_forms(url, final_data)

if send_memoire:
    for course in ['Mémoire']:
        for promo in promos: 
            for cursus in ['Bootcamp & Continu - Full-time & Part-time']: 
                for project in ["Autre"]:

                    final_data = get_values(course,promo,cursus,project)
                    
                    print(course,promo,cursus,"---",project)
                    r = send_forms(url, final_data)