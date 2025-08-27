import datetime
import random

def get_song_trivia(artist, song_title):
    """
    Generates placeholder trivia for a given artist and song.
    In a real app, this would call an external API.
    """
    artist = artist.strip().title()
    song_title = song_title.strip().title()

    trivia_templates = [
        f"Did you know that {artist} originally wrote '{song_title}' on a napkin in a cafe?",
        f"'{song_title}' was a huge hit for {artist}, reaching #1 in over 15 countries!",
        f"The iconic riff in '{song_title}' was famously discovered by accident during a studio session.",
        f"Believe it or not, {artist} wasn't a huge fan of '{song_title}' at first, but it went on to become one of their most beloved songs.",
        f"{artist} has won numerous awards, and '{song_title}' is often cited by critics as one of their masterpieces."
    ]
    return random.choice(trivia_templates)

def get_daily_trivia():
    """
    Generates a fun fact for the current day.
    """
    now = datetime.datetime.now()
    day_of_year = now.timetuple().tm_yday

    daily_templates = [
        f"On this day in history, something amazing probably happened! It's day {day_of_year} of the year, after all.",
        "Today is a great day to sing your heart out. Fun fact: singing can reduce stress and improve your mood!",
        "A fun fact for today: The first karaoke machine was invented in Japan in the 1970s. Look how far we've come!",
        f"Happy {now.strftime('%A')}! Did you know that this day of the week is named after a mythological god? Time to sing a song of epic proportions!"
    ]
    return random.choice(daily_templates)

def get_kj_banter(singer_name, artist, song_title):
    """
    Generates placeholder KJ banter for the next singer and song.
    """
    singer_name = singer_name.strip().title()
    artist = artist.strip().title()
    song_title = song_title.strip().title()

    banter_templates = [
        f"Alright everyone, put your hands together for the one, the only, {singer_name}! They're about to blow us away with '{song_title}' by {artist}!",
        f"Up next, we've got the legendary {singer_name}! They've chosen a classic from {artist}. Get ready for '{song_title}'!",
        f"Give it up for {singer_name}! They're taking on a real challenge with this {artist} hit. Let's show them some love as they sing '{song_title}'!",
        f"Who's ready for some more great music? I know I am! Please welcome to the stage the amazing {singer_name}, singing '{song_title}'!"
    ]
    return random.choice(banter_templates)

if __name__ == '__main__':
    # Example usage:
    print("--- Song Trivia ---")
    print(get_song_trivia("Queen", "Bohemian Rhapsody"))
    print("\n--- Daily Trivia ---")
    print(get_daily_trivia())
    print("\n--- KJ Banter ---")
    print(get_kj_banter("Tom", "Billy Joel", "Piano Man"))
