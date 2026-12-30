"""The few things a person has to settle. Each names words on the page; the build stops if they are gone. No premise is written here."""
SKIP = {"The Rehearsal": "unscripted: listed under comedy, but its page calls it docu-comedy, with ordinary people",
        "The Ricky Gervais Show": "unscripted: animated versions of recorded podcast conversations"}

# title: (status_kind, words in the sentence that says so)
STATUS = {
    "Succession": ("ended", "confirmed that the series would conclude with the fourth season"),
    "Togetherness": ("cancelled", "Togetherness was canceled after two seasons"),
    "Love Life": ("cancelled", "Love Life was canceled after two seasons"),
    "Crashing": ("cancelled", "would not be picked up for a fourth season"),
    "Euphoria": ("ended", "HBO confirmed that the series had concluded after three seasons"),
    "Peacemaker": ("ended", "The second and final season premiered on"),
    "The No. 1 Ladies' Detective Agency": ("cancelled", "cancelled after one season despite"),
    "Big Love": ("ended", "before concluding its run on March 20, 2011"),
    "The Comeback": ("ended", "it was renewed for a third and final season"),
    "The Flight Attendant": ("ended", "would not return for Season 3"),
}

# title: (world id, words in the sentence that says so)
WORLD = {
    "Game of Thrones": ("westeros", "continents of Westeros and Essos"),
    "Dune: Prophecy": ("dune", "prequel to the Denis Villeneuve film trilogy"),
    "It: Welcome to Derry": ("it", "prequel to the films It (2017)"),
    "Lanterns": ("dc-universe", "in the DC Universe (DCU)"),
    "Creature Commandos": ("dc-universe", "in the DC Universe (DCU)"),
    "Peacemaker": ("dc-universe", "in the DC Universe (DCU)"),
    "Harry Potter": ("wizarding-world", "part of the Wizarding World franchise"),
    "Watchmen": ("watchmen", "sequel to the 1986 DC Comics series Watchmen"),
    "The New Pope": ("the-young-pope", "continuation of the 2016 series The Young Pope"),
    "Stuart Fails to Save the Universe": ("the-big-bang-theory", "television series in the franchise"),
    "Gossip Girl": ("gossip-girl", "standalone series in a shared universe"),
    "Pretty Little Liars": ("pretty-little-liars", "in the Pretty Little Liars franchise"),
    "And Just Like That...": ("sex-and-the-city", "sequel of the HBO television series Sex and the City"),
    "Velma": ("scooby-doo", "from the Scooby-Doo franchise"),
    "Adventure Time: Fionna and Cake": ("adventure-time", "in the Adventure Time franchise"),
    "Kite Man: Hell Yeah!": ("harley-quinn", "spin-off of Harley Quinn"),
}

# Lead sentences to take, by words they contain, where the general rule picks too few or the wrong ones. Whole sentences only.
LEAD = {
    "Euphoria": ["stars Zendaya as", "follows a group of high schoolers"],
    "Here and Now": ["focuses on a contemporary", "plot involves many issues"],
    "The Sympathizer": ["follows the Captain", "While living within a community", "He struggles between"],
    "The Brink": ["It focuses on a geopolitical crisis"],
    "Industry": ["follows the personal and professional lives"],
    "High Maintenance": ["The show follows The Guy", "Each episode focuses on different characters"],
    "A Black Lady Sketch Show": ["consists of comedy sketches"],
    "Julia": ["based on the life of Julia Child"],
    "Big Love": ["stars Bill Paxton as the patriarch", "charts the family's life"],
    "Treme": ["It begins three months after Hurricane Katrina"],
    "Luck": [],                                # its one candidate sentence is about who directed the pilot
    "Little Britain USA": ["As in the British series"],
    "The No. 1 Ladies' Detective Agency": ["The novels focus on"],
    "Life's Too Short": ["starring Warwick Davis, about", "Davis plays a fictionalised version"],
    "Generation Kill": ["embedded reporter with the US Marine Corps"],
    "House of Saddam": ["charted the rise and fall"],
    "The Pacific": ["focuses on the United States Marine", "centers on the experiences", "features the 1st Marine Division"],
    "Angry Boys": ["Lilley plays multiple characters"],
    "Ja'mie: Private School Girl": ["It is set at an exclusive", "during her final weeks"],
    "Jonah from Tonga": ["follows Jonah Takalua", "At the conclusion of that series", "In this series, his father"],
    "The Life & Times of Tim": ["about a hapless man", "Throughout the series, Tim"],
    "Chespirito: Not Really on Purpose": ["based on the life of actor"],
}
# These have a section by the right name that does not say what the show is about; the lead is used instead.
LEAD_FIRST = {"The Tourist"}
