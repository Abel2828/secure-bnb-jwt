# SecureB&B - Architettura Ibrida JWT

Questo progetto implementa un sistema di controllo accessi fisici (serrature smart) per strutture ricettive. L'obiettivo dell'infrastruttura è eliminare i colli di bottiglia e la latenza tipici dei sistemi puramente relazionali (Stateful), delegando l'apertura delle porte alla crittografia (Stateless).

## Architettura del Sistema

Il progetto si divide in tre fasi distinte per separare la logica di business dalla validazione degli accessi:

1. **Gestione Prenotazioni (Stateful):** Utilizzo PostgreSQL per validare le date di check-in/check-out e prevenire l'overbooking.
2. **Emissione Chiavi (Ponte Crittografico):** Al momento dell'approvazione, il backend FastAPI genera un Access Token (breve durata) e un Refresh Token (lunga durata) firmati in HS256.
3. **Validazione Accessi (Stateless):** La porta verifica la firma del JWT senza interrogare PostgreSQL. L'unica chiamata esterna è verso Redis per verificare se la chiave è stata revocata in emergenza.

## Stack Tecnologico

* **Backend:** Python, FastAPI, SQLAlchemy
* **Database Relazionale:** PostgreSQL
* **Cache & Blacklist:** Redis
* **Frontend:** HTML, Vanilla JavaScript, Tailwind CSS
* **Infrastruttura:** Docker, Docker Compose

## Funzionalità Principali

* **Token Rotation:** Gli Access Token scadono ogni 15 minuti. L'app simula una richiesta in background per ruotare i token, bruciando quelli vecchi per prevenire attacchi di tipo *Replay*.
* **Revoca d'Emergenza:** Un host può bloccare una chiave prima della sua scadenza inserendo l'ID del JWT (JTI) in una Blacklist su Redis, bloccando la porta istantaneamente e liberando la stanza su DB.
* **Simulatore NFC:** Un'interfaccia frontend che permette di intercettare il payload dei token (JWT X-Ray) e simulare l'apertura fisica testando le regole di autorizzazione (RBAC).

## Come avviare il progetto

Per testare l'infrastruttura in locale, assicurati di avere Docker installato sul tuo computer.

1. Clona questo repository.
2. Crea un file `.env` nella root del progetto inserendo le seguenti variabili:
   DATABASE_URL=postgresql://postgres:password123@db:5432/securebnb
   REDIS_URL=redis://redis:6379/0
   JWT_SECRET=chiave_segreta_12345!
3. Apri il terminale nella cartella del progetto e lancia:
   docker-compose up --build
4. Apri il file `index.html` nel tuo browser per accedere alla dashboard.