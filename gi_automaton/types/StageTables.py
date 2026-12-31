# The stages of the picker. A stage's id is its place in its table, and the saves hold ids: add at the end only.

# (artifact sets, domain), oldest first
ARTIFACTS = (
    ("Maiden Beloved / Viridescent Venerer", "Valley of Remembrance"),
    ("Thundersoother / Thundering Fury", "Midsummer Courtyard"),
    ("Lavawalker / Crimson Witch of Flames", "Hidden Palace of Zhou Formula"),
    ("Noblesse Oblige / Bloodstained Chivalry", "Clear Pool and Mountain Cavern"),
    ("Archaic Petra / Retracing Bolide", "Domain of Guyun"),
    ("Blizzard Strayer / Heart of Depth", "Peak of Vindagnyr"),
    ("Tenacity of the Millelith / Pale Flame", "Ridge Watch"),
    ("Shimenawa's Reminiscence / Emblem of Severed Fate", "Momiji-Dyed Court"),
    ("Husk of Opulent Dreams / Ocean-Hued Clam", "Slumbering Court"),
    ("Vermillion Hereafter / Echoes of an Offering", "The Lost Valley"),
    ("Deepwood Memories / Gilded Dreams", "Spire of Solitary Enlightenment"),
    ("Desert Pavilion Chronicle / Flower of Paradise Lost", "City of Gold"),
    ("Nymph's Dream / Vourukasha's Glow", "Molten Iron Fortress"),
    ("Marechaussee Hunter / Golden Troupe", "Denouement of Sin"),
    ("Song of Days Past / Nighttime Whispers in the Echoing Woods", "Waterfall Wen"),
    ("Fragment of Harmonic Whimsy / Unfinished Reverie", "Faded Theater"),
    ("Scroll of the Hero of Cinder City / Obsidian Codex", "Sanctum of Rainbow Spirits"),
    ("Long Night's Oath / Finale of the Deep Galleries", "Derelict Masonry Dock"),
    ("Night of the Sky's Unveiling / Silken Moon's Serenade", "Frostladen Machinery"),
    ("Aubade of Morningstar and Moon / A Day Carved From Rising Winds", "Moonchild's Treasures"),
    ("Celestial Gift / Disenchantment in Deep Shadow", "Thorny Crown of the Mountain Wind"),
    ("Scarlet Proof / Heart of the Furnace", "Inverted Glacier"),
    ("Epochal Advent / Empyrean Sojourn", "Shadow-Tarnished Scars"),
)

# (domain, its three series): Monday and Thursday, Tuesday and Friday, Wednesday and Saturday
WEAPON_MATERIALS = (
    ("Cecilia Garden", (
        "Scattered Piece of Decarabian's Dream",
        "Boreal Wolf's Nostalgia",
        "Dream of the Dandelion Gladiator",
    )),
    ("Hidden Palace of Lianshan Formula", (
        "Divine Body from Guyun",
        "Mist Veiled Primo Elixir",
        "Chunk of Aerosiderite",
    )),
    ("Court of Flowing Sand", (
        "Golden Branch of a Distant Sea",
        "Narukami's Valor",
        "Mask of the Kijin",
    )),
    ("Tower of Abject Pride", (
        "Golden Talisman of the Forest Dew",
        "Oasis Garden's Truth",
        "Olden Days of Scorching Might",
    )),
    ("Echoes of the Deep Tides", (
        "Echo of an Ancient Chord",
        "Essence of Pure Sacred Dewdrop",
        "Golden Goblet of the Pristine Sea",
    )),
    ("Ancient Watchtower", (
        "Blazing Sacrificial Heart's Splendor",
        "Delirious Divinity of the Sacred Lord",
        "Night-Wind's Mystic Revelation",
    )),
    ("Lost Mooncourt", (
        "Artful Device Wish",
        "Blaze of Long Night Flint",
        "Aureate Radiance of the Far-North Scions",
    )),
    ("Scars of Cursed Obsession", (
        "Triumph of the Pale Star Army",
        "Revelry of the Cellared Spiritual Nectar",
        "The Frost Emperor's Farewell",
    )),
)

# (domain, its three series): Monday and Thursday, Tuesday and Friday, Wednesday and Saturday
TALENT_MATERIALS = (
    ("Forsaken Rift", (
        "Philosophies of Freedom",
        "Philosophies of Resistance",
        "Philosophies of Ballad",
    )),
    ("Taishan Mansion", (
        "Philosophies of Prosperity",
        "Philosophies of Diligence",
        "Philosophies of Gold",
    )),
    ("Violet Court", (
        "Philosophies of Transience",
        "Philosophies of Elegance",
        "Philosophies of Light",
    )),
    ("Steeple of Ignorance", (
        "Philosophies of Admonition",
        "Philosophies of Ingenuity",
        "Philosophies of Praxis",
    )),
    ("Pale Forgotten Glory", (
        "Philosophies of Equity",
        "Philosophies of Justice",
        "Philosophies of Order",
    )),
    ("Blazing Ruins", (
        "Philosophies of Contention",
        "Philosophies of Kindling",
        "Philosophies of Conflict",
    )),
    ("Lightless Capital", (
        "Philosophies of Moonlight",
        "Philosophies of Elysium",
        "Philosophies of Vagrancy",
    )),
    ("Relics of the Fallen Grace", (
        "Philosophies of Charity",
        "Philosophies of Fortitude",
        "Philosophies of Glory",
    )),
)

# (key of its weekly lock, boss, domain)
TROUNCE_DOMAINS = (
    ("Stormterror", "Stormterror", "Confront Stormterror"),
    ("Andrius", "The Game Before the Gate", "Unresolved Chess Game"),
    ("Azhdaha", "Azhdaha", "Beneath the Dragon-Queller"),
    ("Childe", "Childe", "Enter the Golden House"),
    ("RaidenShogun", "Raiden Shogun", "End of the Oneiric Euthymia"),
    ("Signora", "La Signora", "Narukami Island: Tenshukaku"),
    ("Doctor", "The Doctor", "Binding Field of Universal Nirvana"),
    ("Scaramouche", "Shouki no Kami", "Joururi Workshop"),
    ("Apep", "Guardian of Apep's Oasis", "The Realm of Beginnings"),
    ("Knave", "The Knave", "Scattered Ruins"),
    ("Narwhal", "All-Devouring Narwhal", "Shadow of Another World"),
    ("PrimalFire", "Lord of Eroded Primal Fire", "Stone Stele Records"),
    ("FalseMoon", "Heretic of the False Moon", "False Moon Institute"),
    ("Algorithms", "Matrix of Transcendent Algorithms", "Wandering Tide of the Loneborn"),
)
