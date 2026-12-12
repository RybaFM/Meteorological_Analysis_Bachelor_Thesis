from ogimet_service import OgimetService

ogimetService = OgimetService()

while True:
    print("Hello! This programm downloads synop data from ogimet as txt for chosen stations, years and months.")
    print("All files will be downloaded to the folder from which you run the script")
    print("Dobry den! Tento program sťahuje synoptické údaje z Ogimetu ako txt pre zvolené stanice, roky a mesiace.")
    print("Všetky súbory sa uložia do priečinka, z ktorého spúšťate tento skript.")
    print("Enter stations separated by commas without spaces (Example: '11858,11903,11978').")
    print("Zadajte stanice oddelené čiarkami bez medzier (Príklad: '11858,11903,11978').")
    stations = input().split(',')
    print("Enter years separated by commas without spaces (Example: '2024,2025').")
    print("Zadajte roky oddelené čiarkami bez medzier (Príklad: '2024,2025').")
    years = [int(year) for year in input().split(',')]
    print("Enter months, comma between months")
    print("Zadajte mesiace, čiarku medzi mesiacmi")
    print("(Example/Priklad: '5,6,7,8,9,10').")
    months = [int(month) for month in input().split(',')]
    print("Downloading...")
    print("Sťahuje sa...")
    ogimetService.download_all(stations, years, months)
    print("Downloading finished.")
    print("Sťahovanie dokončené.")
    print("Exit/Ukončiť?? (y/n)")
    if input() == "y":
        break
    
