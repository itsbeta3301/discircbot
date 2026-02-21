import os
import random
import threading
import time
import socket
import re
import discord

# ======================================= The config itself ========================================

TOKEN = "token here!"

# This one is used for discord
DISCORD_REPLY_COOLDOWN = 2

# This one is for IRC

IRC_SERVER = "irc.universium.one"
IRC_PORT = 6667
IRC_NICK = "Shatoofi" 
IRC_CHANNEL = "#the-chat"

# ==================================================================================================

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)

last_reply_time = 0
data_lock = threading.Lock()
data = ""

# ============================= The data loader (its for the chatlogs) =============================

def update_data():
    global data
    while True:
        combined = ""

        for filename in os.listdir("."):
            if filename.endswith(".txt"):
                    try:
                        with open(filename, "r", encoding="utf-8") as f:
                            combined += f.read()
                    except:
                        pass
                
        with data_lock:
            data = combined

        time.sleep(5)

threading.Thread(target=update_data, daemon=True).start()

# ==================================== The monstrosity itself ======================================

def generate_response(message):

    global data

    with data_lock:
        local_data = data

    if not local_data.strip():
        return ""

    dataarray = local_data.split("\n")
    msgarray = message.split()

    if not msgarray:
        return ""
    
    startlist = []
    finalmessage = ""

    for i in range(len(dataarray) - 1):
        current_line = dataarray[i].strip()
        next_line = dataarray[i + 1].strip()

        if not current_line or not next_line:
            continue

        eachdata = current_line.split()
        next_words = next_line.split()

        if not eachdata or not next_line:
            continue

        if eachdata[-1].lower() == msgarray[-1].lower():
            startlist.append(next_words[0])

            if len(eachdata) > 1 and len(msgarray) > 1:
                if eachdata[-2].lower() == msgarray[-2].lower():
                    for _ in range(3):
                        startlist.append(next_words[0])

    if startlist:
        currentword = random.choice(startlist)
        finalmessage = currentword

        for _ in range(random.randint(5, 15)):
            nextword = []

            for line in dataarray:
                words = line.split()
                for j in range(len(words) - 1):
                    if currentword.lower() == words[j].lower():
                        nextword.append(words[j + 1])

            if nextword:
                currentword = random.choice(nextword)
                finalmessage += " " + currentword
            else:
                break                   

    return finalmessage

# ========================================== The IRC bot ===========================================

def start_irc():
    irc = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    irc.connect((IRC_SERVER, IRC_PORT))

    irc.send(f"NICK {IRC_NICK}\r\n".encode())
    irc.send(f"USER {IRC_NICK} 0 * :Shatoofi Crossplatform Chatbot\r\n".encode())

    while True:
        try:
            response = irc.recv(2048).decode(errors="ignore")
            print("[IRC RAW]", response.strip())

            # Respond to PING
            if response.startswith("PING"):
                irc.send(response.replace("PING", "PONG").encode())
                continue

            # Join channel after welcome message
            if " 001 " in response:
                irc.send(f"JOIN {IRC_CHANNEL}\r\n".encode())
                continue

            # Handle messages
            if "PRIVMSG" in response:
                parts = re.search(r":(.+?)!(.+?) PRIVMSG (.+?) :(.+)", response)
                if not parts:
                    continue

                user = parts.group(1)
                channel = parts.group(3)
                text = parts.group(4).strip()

                # Prevent bot replying to itself
                if user.lower() == IRC_NICK.lower():
                    continue

                if not text:
                    continue

                triggered = False
                cleaned = text

                # Check for command
                if text.startswith("!"):
                    triggered = True
                    cleaned = text[1:].strip()

                # Check for mention
                elif IRC_NICK.lower() in text.lower():
                    triggered = True
                    cleaned = re.sub(
                        re.escape(IRC_NICK),
                        "",
                        text,
                        flags=re.IGNORECASE
                    ).strip()

                # Log ONLY normal chat (no commands / no mentions)
                if not triggered:
                    with open("chatlog.txt", "a", encoding="utf-8") as f:
                        f.write(cleaned + "\n")

                # Generate reply
                if triggered:
                    reply = generate_response(cleaned)

                    if not reply:
                        reply = "..."

                    irc.send(f"PRIVMSG {channel} :{reply}\r\n".encode())

        except Exception as e:
            print("IRC Error:", e)
            time.sleep(5)

# ============================= Discord Events (wonder if it'll work with IRC) =====================

@client.event
async def on_ready():
    print(f"uhhhhh Shatoofi! {client.user}")

@client.event
async def on_message(message):
    global last_reply_time

    if message.author.bot:
        return
    
# this is a script for cleaning the mentions from the .txt files 
# i could of made this easier by just making the bot ignore the mentions but im too lazy

    cleaned = re.sub(r"<@!?\d+>", "", message.content)
    cleaned = re.sub(r"<@&\d+>", "", cleaned)
    cleaned = cleaned.replace("@everyone", "")
    cleaned = cleaned.replace("@here", "")
    cleaned = cleaned.replace("\n", " ").strip()

    if cleaned:
        with open("chatlog.txt", "a", encoding="utf-8") as f:
            f.write(cleaned + "\n")

    # cooldown so it doesnt spam
    if time.time() - last_reply_time < DISCORD_REPLY_COOLDOWN:
        return
    
    # and this is for command on mention
    if client.user in message.mentions:
        reply = generate_response(cleaned)

        if not reply:
            reply = "..."

    await message.channel.send(
        reply,
    allowed_mentions=discord.AllowedMentions.none()
)

last_reply_time = time.time()

# ==================================================================================================

threading.Thread(target=start_irc, daemon=True).start()
client.run(TOKEN)