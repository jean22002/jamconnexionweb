#!/bin/bash
API=$(grep REACT_APP_BACKEND_URL /app/frontend/.env | cut -d= -f2)
login(){ curl -s -X POST "$API/api/auth/login" -H "Content-Type: application/json" -d "{\"email\":\"$1\",\"password\":\"test\"}" | python3 -c "import sys,json;print(json.load(sys.stdin)['token'])"; }
VT=$(login bar@gmail.com); MT=$(login test@gmail.com); HV="Authorization: Bearer $VT"; HM="Authorization: Bearer $MT"; J="Content-Type: application/json"
curl -s "$API/api/meta/artist-categories"; echo
S1=$(curl -s -X POST "$API/api/planning" -H "$HV" -H "$J" -d '{"date":"2027-09-10","time":"21:00","title":"B242","artist_categories":["Solo","Groupe de reprise"]}' | python3 -c "import sys,json;print(json.load(sys.stdin)['id'])")
curl -s "$API/api/planning/$S1" | python3 -c "import sys,json;print('GET ->',json.load(sys.stdin)['artist_categories'])"
curl -s -X PATCH "$API/api/planning/$S1" -H "$HV" -H "$J" -d '{"artist_categories":["Duo","Tous"]}' | python3 -c "import sys,json;print('PATCH legacy Tous ->',json.load(sys.stdin)['artist_categories'])"
curl -s -X PATCH "$API/api/planning/$S1" -H "$HV" -H "$J" -d '{"artist_categories":["Groupe (4+)"]}' | python3 -c "import sys,json;print('PATCH Groupe (4+) ->',json.load(sys.stdin)['artist_categories'])"
echo "--- solo on group-only slot"; curl -s -w " %{http_code}\n" -X POST "$API/api/applications" -H "$HM" -H "$J" -d "{\"planning_slot_id\":\"$S1\"}"
read BN BT <<< $(cd /app/backend && python3 -c "
import os;from pymongo import MongoClient;from dotenv import load_dotenv;load_dotenv('.env')
db=MongoClient(os.environ['MONGO_URL'])[os.environ['DB_NAME']]
u=db.users.find_one({'email':'test@gmail.com'});m=db.musicians.find_one({'user_id':u['id']})
b=[x for x in m.get('bands',[]) if x.get('band_type')][0]; print(b['name'].replace(' ','_'), b['band_type'].replace(' ','_'))")
BN=${BN//_/ }; BT=${BT//_/ }; echo "band=$BN type=$BT"
curl -s -X PATCH "$API/api/planning/$S1" -H "$HV" -H "$J" -d "{\"artist_categories\":[\"$BT\"]}" >/dev/null
echo "--- band matching type"; curl -s -o /dev/null -w "%{http_code}\n" -X POST "$API/api/applications" -H "$HM" -H "$J" -d "{\"planning_slot_id\":\"$S1\",\"band_name\":\"$BN\"}"
curl -s -X PATCH "$API/api/planning/$S1" -H "$HV" -H "$J" -d '{"artist_categories":[]}' >/dev/null
cd /app/backend && python3 -c "
import os;from pymongo import MongoClient;from dotenv import load_dotenv;load_dotenv('.env')
db=MongoClient(os.environ['MONGO_URL'])[os.environ['DB_NAME']]
db.applications.delete_many({'planning_slot_id':'$S1'}); db.planning_slots.delete_one({'id':'$S1'}); db.notifications.delete_many({'message':{'\$regex':'2027-09-10'}}); print('cleaned')"
