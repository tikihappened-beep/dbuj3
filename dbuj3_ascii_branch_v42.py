#!/usr/bin/env python3
"""
Dragonball Ultimate Journey 3 (v16)
Standalone Tkinter + Optional PIL RPG Client with Session-Authenticated TCP Multiplayer,
Optional TLS, Host-Authoritative Combat, Persistent Player/Character IDs, Dynamic Party Co-op,
Remote PvP Challenges, Live Chat & Shared World Updates, Sub-Areas,
Owned Home Areas & Furniture Management, Toggleable 5s Auto-Training & Gravity/Weight Scaling,
Physical Dragon Balls (Earth & Namek sets) + Shenron/Porunga Wishes,
Round-Based Multi-Combatant Combat with Speed Initiative, 3 Actions/Turn, HP/Ki/Stamina,
Dodge/Block/Counter + 1-10 Power Struggles, Tooltips & Portraits, Passive Recovery,
Saga Selection & Party Co-op, Separate Area/Planet Destruction with Confirmation,
Full Moon Phases (6h IRL, Earth only), 4h Budokai (50,000 Zeni), Hourly Boss Invasion Events,
Expanded Weighted Gear, 400-piece Tiered Armor, Durability, Earth Lunar Cycle, and Afterlife Routing.
"""

import hashlib
import heapq
import hmac
import ssl
import json
import math
import os
import re
import random
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import uuid
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog

try:
    from PIL import Image, ImageTk, ImageDraw
    HAS_PIL = True
except Exception:
    HAS_PIL = False

GAME_TITLE = "Dragonball Ultimate Journey 3 — ASCII Experimental v32"
SAVE_FILE = "dbuj3_ascii_branch_save.json"
MAX_CHARS = 10
SECONDS_PER_INGAME_YEAR = 30 * 24 * 3600
SECONDS_PER_INGAME_WEEK = (30 * 24 * 3600) / 4.0
DESTRUCTION_GRACE_SECONDS = 600
NPC_RESPAWN_SECONDS = 150
DEFAULT_PORT = 42077

# World Event Timings (IRL)
FULL_MOON_CYCLE_SECONDS = 6 * 3600        # Earth full moon returns every 6 IRL hours
FULL_MOON_ACTIVE_SECONDS = 20 * 60
BUDOKAI_CYCLE_SECONDS = 4 * 3600          # Once every 4 IRL hours
BUDOKAI_ACTIVE_SECONDS = 20 * 60
BUDOKAI_GRACE_SECONDS = 5 * 60
INVASION_CYCLE_SECONDS = 3600             # Once per 1 IRL hour
INVASION_ACTIVE_SECONDS = 20 * 60         # Active for 20 minutes

BASIC_MASTER_PHYSICAL_SKILLS = [
    "Punch",
    "Kick",
    "Uppercut",
    "Axehandle",
    "Knee",
    "Elbow",
]

RACES = {
    "Saiyan": {
        "desc": "Forged in battle and driven by an unbreakable warrior spirit. Saiyans grow stronger through hard-earned Zenkais, fight with greater resolve when near defeat, and retain their iconic tails and Oozaru potential.",
        "racials": ["Zenkai Boost", "Warrior Pride", "Slow Prime Aging", "Saiyan Tail"], "aging_rate": 0.65, "max_age": 115, "can_create_directly": True, "genders": ["Male", "Female"], "train_xp_mult": 1.05, "train_pl_mult": 1.05,
        "transforms": [("Great Ape (Oozaru)",500,10.0),("Super Saiyan",150000,50.0),("Super Saiyan Second Grade",350000,65.0),("Super Saiyan Third Grade",700000,75.0),("Super Saiyan Full Power",1100000,80.0),("Super Saiyan 2",1500000,100.0),("Super Saiyan 3",12000000,400.0)]
    },
    "Half-Saiyan": {
        "desc": "A rare fusion of human heart and Saiyan fire. Their emotions ignite into escalating combat fury, while the same near-death breakthroughs that shape Saiyans can drive their growth.",
        "racials": ["Hybrid Potential", "Rage Surge", "Zenkai Boost"], "aging_rate": 0.85, "max_age": 100, "can_create_directly": True, "genders": ["Male", "Female"], "train_xp_mult": 1.15, "train_pl_mult": 1.10,
        "transforms": [("Super Saiyan",100000,50.0),("Super Saiyan Second Grade",300000,65.0),("Super Saiyan Third Grade",600000,75.0),("Super Saiyan Full Power",1000000,80.0),("Super Saiyan 2",1500000,100.0),("Super Saiyan 3",9000000,400.0)]
    },
    "Earthling": {
        "desc": "Masters of discipline and ingenuity, Earthlings turn precision and ki control into an edge. Their steady spirit keeps their energy flowing even in the heat of battle.",
        "racials": ["Martial Ingenuity", "Underdog"], "aging_rate": 1.0, "max_age": 95, "can_create_directly": True, "genders": ["Male", "Female"], "train_xp_mult": 1.10, "train_pl_mult": 1.10, "transforms": []
    },
    "Namekian": {
        "desc": "Ancient guardians with remarkable regenerative biology. Namekians can spend their own ki to restore severed limbs in the middle of a fight, then naturally recover remaining limb loss after battle.",
        "racials": ["Cellular Regeneration"], "aging_rate": 0.45, "max_age": 250, "can_create_directly": True, "genders": ["Neuter"], "train_xp_mult": 1.0, "train_pl_mult": 1.0,
        "transforms": [("Great Namekian (Giant)",15000,4.0),("Super Namekian",250000,25.0)]
    },
    "Frieza's Race": {
        "desc": "A fearsome lineage of conquerors whose strength grows with every fallen rival. Their chilling presence becomes more oppressive with each kill, up to five accumulated surges.",
        "racials": ["Cold Tyranny"], "aging_rate": 0.5, "max_age": 220, "can_create_directly": True, "genders": ["Male", "Female", "Neuter"], "train_xp_mult": 1.25, "train_pl_mult": 1.25,
        "transforms": [("Second Form",25000,2.0),("Third Form",120000,4.5),("True Form",500000,12.0),("100% Full Power",3000000,25.0)]
    },
    "Android": {
        "desc": "Engineered combatants with a durable chassis and the ability to siphon hostile energy. Androids do not age and can turn an enemy's ki into their own reserve.",
        "racials": ["Ki Absorption", "Immortal Chassis"], "aging_rate": 0.0, "max_age": 9999, "can_create_directly": True, "genders": ["Male", "Female", "Neuter"], "train_xp_mult": 0.95, "train_pl_mult": 1.0,
        "transforms": [("Overclock Mode",40000,3.0),("Hyper Drive",400000,12.0),("Super Overdrive",3500000,35.0)]
    },
    "Bio-Android": {
        "desc": "A living weapon built to evolve through absorption. Their adaptive tail can assimilate weakened foes, while regenerative cells let them restore severed limbs by spending ki.",
        "racials": ["Tail Absorption", "Cellular Regeneration", "Evolutionary Cells"], "aging_rate": 0.0, "max_age": 9999, "can_create_directly": True, "genders": ["Male", "Female", "Neuter"], "train_xp_mult": 0.25, "train_pl_mult": 0.30,
        "transforms": [("Imperfect Form",10000,1.8),("Semi-Perfect Form",250000,6.0),("Perfect Form",2500000,22.0),("Super Perfect Form",15000000,65.0)]
    },
    "Majin": {
        "desc": "Malleable magical beings whose bodies can reform from devastating wounds. Majins can reshape themselves to restore limbs and injuries, or absorb a weakened foe into their living putty-like form.",
        "racials": ["Elasticity & Reform", "Magic Absorption"], "aging_rate": 0.25, "max_age": 600, "can_create_directly": True, "genders": ["Male", "Female", "Neuter"], "train_xp_mult": 0.20, "train_pl_mult": 0.25,
        "transforms": [("Evil / Super Majin",200000,12.0),("Kid / Pure Majin",2500000,35.0)]
    },
    "Kai / Supreme Kai": {
        "desc": "Divine guardians attuned to the flow of ki. Supreme Kais begin with the Sense technique and can channel immense sacred energy to restore an ally's vitality during battle.",
        "racials": ["Divine Ki Sense", "Sacred Healing", "Longevity"], "aging_rate": 0.1, "max_age": 1000, "can_create_directly": True, "genders": ["Neuter"], "train_xp_mult": 1.05, "train_pl_mult": 1.05, "transforms": []
    },
        "Cerealian": {
        "desc": "Elite marksmen with extraordinary perception. Cerealians focus their ki into devastating precision strikes and can read an opponent's movement to make defense far more demanding.",
        "racials": ["Pinpoint Vital Lock", "Keen Sensory Sight"], "aging_rate": 0.6, "max_age": 180, "can_create_directly": True, "genders": ["Male", "Female"], "train_xp_mult": 1.0, "train_pl_mult": 1.0,
        "transforms": [("Focused Eye State",90000,9.0)]
    },
}


RACIAL_TRAIT_TOOLTIPS = {
    "Zenkai Boost": "After surviving a near-fatal battle and recovering, permanently raises all four base stats by 10%. Can trigger three times per character; a Dragon Ball wish can reset the uses.",
    "Warrior Pride": "When a Saiyan falls below 25% HP in combat, all four combat stats rise by 10% for the remainder of the battle.",
    "Slow Prime Aging": "Saiyans age at 0.65x the standard rate.", "Saiyan Tail": "Saiyans retain their tail and can access Great Ape (Oozaru) during Earth's full moon.",
    "Hybrid Potential": "Half-Saiyans receive 1.15x training XP and 1.10x training PL.",
    "Rage Surge": "Every two combat rounds, a Half-Saiyan gains a stack of Rage Surge, up to five. Each stack increases all combat stats by 5%.",
    "Martial Ingenuity": "At the beginning of each combat round, Earthlings regenerate 5% of their maximum Ki.", "Underdog": "Earthlings have no innate racial transformations; their strength comes from technique and training.",
    "Cellular Regeneration": "Namekians and Bio-Androids can use Regenerate Limb in combat by spending Ki. Any remaining severed limbs are restored after combat ends.",
    "Cold Tyranny": "Each NPC or player kill permanently adds a Cold Tyranny stack, up to five. Each stack raises all four stats by 1%.",
    "Ki Absorption": "Androids can use Absorb in combat and can absorb incoming ki attacks through the defense option.", "Immortal Chassis": "Androids do not age.",
    "Tail Absorption": "Bio-Androids can absorb targets below 10% HP with Absorb with Tail and assimilate their known techniques.", "Evolutionary Cells": "Bio-Androids receive reduced training gains: 0.25x XP and 0.30x PL.",
    "Elasticity & Reform": "Majins can regenerate severed limbs and injuries with Elastic Reform in combat, spending Ki. Remaining severed limbs are restored after combat.", "Magic Absorption": "Majins can use Putty Absorption on an enemy below 10% HP to absorb them and assimilate their known techniques.",
    "Divine Ki Sense": "Kai characters begin with the Sense technique.", "Sacred Healing": "Kai characters can use Sacred Healing to restore 25% of a target's maximum HP at a high Ki cost.", "Longevity": "Kai age at 0.10x the standard rate.",
    "Pinpoint Vital Lock": "All Ki attacks by Cerealians deal 10% more damage.", "Keen Sensory Sight": "Once per combat, Cerealians can activate Keen Sight. For the current round, opponents pay twice the normal Stamina to dodge or block their attacks.",
}


def racial_trait_tooltip(race_name, trait_name):
    info = RACES.get(race_name, {})
    detail = RACIAL_TRAIT_TOOLTIPS.get(trait_name)
    if detail:
        return f"{trait_name}\n{detail}"
    xp = float(info.get("train_xp_mult", 1.0))
    pl = float(info.get("train_pl_mult", 1.0))
    age = float(info.get("aging_rate", 1.0))
    return (f"{trait_name}\nThis listed trait has no separate mechanical effect documented in the current build.\n"
            f"Implemented {race_name} modifiers: {xp:.2f}x training XP, {pl:.2f}x training PL, and {age:.2f}x standard aging.")


def race_mechanics_summary(race_name):
    info=RACES.get(race_name,{})
    traits=", ".join(info.get("racials",[])) or "None listed"
    xp=float(info.get("train_xp_mult",1.0)); pl=float(info.get("train_pl_mult",1.0))
    aging=float(info.get("aging_rate",1.0))
    forms=", ".join(x[0] for x in info.get("transforms",[])) or "No innate transformations"
    return (f"RACIAL TRAITS: {traits}\n\n{info.get('desc','')}\n\n"
            f"TRAINING: {xp:.2f}x XP and {pl:.2f}x PL gains.\n"
            f"AGING: {aging:.2f}x standard aging rate.\n"
            f"FORMS: {forms}.")

SKILLS_DB = {
    "Regenerate Limb": {"kind":"utility", "power":1.0, "ki_cost":75, "stam_cost":0, "ki_regen":0, "req":{"ki":35,"vit":30}, "desc":"Spend Ki to regenerate one severed limb during combat. Namekian and Bio-Android racial technique."},
    "Elastic Reform": {"kind":"utility", "power":1.0, "ki_cost":110, "stam_cost":0, "ki_regen":0, "req":{"ki":45,"vit":35}, "desc":"Majin body reforms: restores one severed limb and clears injuries during combat."},
    "Putty Absorption": {"kind":"utility", "power":1.0, "ki_cost":45, "stam_cost":0, "ki_regen":0, "req":{"ki":35,"vit":25}, "desc":"Throw a piece of your body at an enemy below 10% HP to absorb them and assimilate their known techniques."},
    "Sacred Healing": {"kind":"utility", "power":1.0, "ki_cost":180, "stam_cost":0, "ki_regen":0, "req":{"ki":80,"vit":50}, "desc":"Restore 25% of an ally's maximum HP with divine energy."},
    "Keen Sensory Sight": {"kind":"utility", "power":1.0, "ki_cost":35, "stam_cost":0, "ki_regen":0, "req":{"ki":35,"spd":35}, "desc":"Once per combat, read the battlefield. Until the round ends, enemies must spend twice as much Stamina to dodge or block your attacks."},
    "Kaioken": {"kind":"utility", "power":1.0, "ki_cost":0, "stam_cost":0, "ki_regen":0, "req":{"vit":35,"ki":35}, "desc":"A dangerous body-overclocking technique. It consumes health each turn; attempting a multiplier beyond your body's power threshold is fatal."},
    "Punch": {"kind": "physical", "power": 1.10, "ki_cost": 0, "stam_cost": 6, "ki_regen": 24, "req": {"str": 20, "spd": 20}, "desc": "Crisp straight punch targeting guard or chin."},
    "Kick": {"kind": "physical", "power": 1.20, "ki_cost": 0, "stam_cost": 8, "ki_regen": 22, "req": {"str": 22, "spd": 24}, "desc": "Snapping round or side kick with knockback."},
    "Absorb": {"kind": "physical", "power": 1.38, "ki_cost": 0, "stam_cost": 9, "ki_regen": 0, "req": {"str": 20, "ki": 20}, "desc": "An Android energy-drain grip that hits harder than a basic punch or kick and restores 5% of the Android's maximum Ki on a successful strike."},
    "Absorb with Tail": {"kind": "physical", "power": 1.78, "ki_cost": 0, "stam_cost": 13, "ki_regen": 0, "req": {"str": 30, "ki": 25}, "desc": "A Bio-Android tail strike with greater force than a basic punch or kick. If the target is reduced below 10% of its maximum HP, the tail absorbs them and assimilates their known techniques."},
    "Knee": {"kind": "physical", "power": 1.28, "ki_cost": 0, "stam_cost": 9, "ki_regen": 20, "req": {"str": 26, "spd": 30}, "desc": "Close-range rising knee strike to the ribs."},
    "Elbow": {"kind": "physical", "power": 1.32, "ki_cost": 0, "stam_cost": 10, "ki_regen": 19, "req": {"str": 28, "spd": 28}, "desc": "Sharp spinning or thrusting elbow blow."},
    "Axehandle": {"kind": "physical", "power": 1.35, "ki_cost": 0, "stam_cost": 11, "ki_regen": 18, "req": {"str": 32, "vit": 28}, "desc": "Heavy double-axe chop crashing downward."},
    "Uppercut": {"kind": "physical", "power": 1.38, "ki_cost": 0, "stam_cost": 12, "ki_regen": 17, "req": {"str": 30, "vit": 25}, "desc": "Rising uppercut that launches foes upward."},
    "Wolf Fang Fist": {"kind": "physical", "power": 1.55, "ki_cost": 0, "stam_cost": 15, "ki_regen": 15, "req": {"str": 42, "spd": 48}, "desc": "Rapid slashing claw-like martial combo."},
    "Kaioken Rush": {"kind": "physical", "power": 1.95, "ki_cost": 0, "stam_cost": 20, "ki_regen": 12, "req": {"str": 80, "vit": 85, "spd": 85}, "desc": "Crimson aura blitz combo."},
    "Instant Transmission Strike": {"kind": "physical", "power": 2.10, "ki_cost": 0, "stam_cost": 22, "ki_regen": 10, "req": {"spd": 130, "ki": 120}, "desc": "Warp-step strike that bypasses standard guard."},
    "Shining Sword Attack": {"kind": "physical", "power": 2.35, "ki_cost": 0, "stam_cost": 26, "ki_regen": 8, "req": {"str": 105, "spd": 115}, "desc": "High-speed slash combo followed by a finisher."},
    "Spirit Sword": {"kind": "physical", "power": 2.60, "ki_cost": 0, "stam_cost": 30, "ki_regen": 6, "req": {"ki": 160, "spd": 155}, "desc": "Piercing golden ki blade strike."},
    "Dragon Fist": {"kind": "physical", "power": 3.55, "ki_cost": 0, "stam_cost": 38, "ki_regen": 4, "req": {"str": 230, "spd": 220, "ki": 190}, "desc": "Golden dragon-wreathed piercing rush."},
    "Sense": {"kind": "utility", "power": 1.0, "ki_cost": 2, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 28, "spd": 25}, "desc": "Sense ki to judge if a target is stronger (and by how much) or weaker."},
    "Suppress": {"kind": "utility", "power": 1.0, "ki_cost": 3, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 35, "spd": 35}, "desc": "Suppress your PL from scouters and basic sensing; high Sense can detect masking."},
    "Power Up": {"kind": "buff", "power": 1.10, "ki_cost": 8, "stam_cost": 0, "ki_regen": 0, "req": {"str": 35, "vit": 35, "ki": 35, "spd": 35}, "desc": "Surge your aura to boost stats. At 100 Mastery, grants a full +10% boost across STR, VIT, KI & SPD!"},
    "Solar Flare (Taiyoken)": {"kind": "stun", "power": 1.15, "ki_cost": 12, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 38, "spd": 42}, "desc": "Blinding flash that stuns the target for 1 turn!"},
    "Multi-Form Technique": {"kind": "utility", "power": 1.0, "ki_cost": 24, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 55, "spd": 60}, "desc": "Divides the user's attributes among three bodies: the original fighter and two durable combat clones. All three are reduced to one-third of the user's normal attributes for the remainder of combat."},
    "Afterimage Strike": {"kind": "utility", "power": 1.25, "ki_cost": 14, "stam_cost": 0, "ki_regen": 0, "req": {"spd": 50, "ki": 40}, "desc": "Leaves an afterimage to evade and counter."},
    "Chocolate Beam (Transfiguration)": {"kind": "stun", "power": 1.50, "ki_cost": 22, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 140, "spd": 110}, "desc": "Majin beam that disorients/stuns the target."},
    "Galactic Donut": {"kind": "stun", "power": 1.45, "ki_cost": 20, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 95, "spd": 90}, "desc": "Ki ring that binds and stuns the foe."},
    "Ki Blast Volley": {"kind": "ki", "power": 1.15, "ki_cost": 20, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 30, "spd": 28}, "desc": "Rapid multi-hit barrage of energy spheres."},
    "Dodon Ray": {"kind": "ki", "power": 1.45, "ki_cost": 28, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 45, "spd": 45}, "desc": "High-piercing Crane School finger beam."},
    "Kamehameha": {"kind": "ki", "power": 1.75, "ki_cost": 36, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 42, "vit": 32}, "desc": "Classic focused blue Turtle School ki wave."},
    "Super Kamehameha": {"kind": "ki", "power": 2.35, "ki_cost": 56, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 95, "vit": 80, "str": 75}, "desc": "Overcharged two-handed Kamehameha blast."},
    "Father-Son Kamehameha": {"kind": "ki", "power": 3.40, "ki_cost": 90, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 220, "str": 200, "vit": 180}, "desc": "Unstoppable one-handed beam struggle finisher."},
    "Warp Kamehameha": {"kind": "ki", "power": 2.65, "ki_cost": 68, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 135, "spd": 145}, "desc": "Instant Transmission point-blank Kamehameha."},
    "Scatter Kamehameha": {"kind": "ki", "power": 1.95, "ki_cost": 44, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 65, "spd": 60}, "desc": "Split ki volley raining down on foes."},
    "Destructo Disc (Kienzan)": {"kind": "ki", "power": 2.10, "ki_cost": 48, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 70, "spd": 68}, "desc": "Razor-sharp spinning disc that slices defenses."},
    "Tri-Beam (Kikoho)": {"kind": "ki", "power": 2.45, "ki_cost": 64, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 85, "vit": 95}, "desc": "Square-framed high-output life-force cannon."},
    "Neo Tri-Beam (Shin Kikoho)": {"kind": "ki", "power": 3.15, "ki_cost": 84, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 160, "vit": 165}, "desc": "Rapid-fire pinning Tri-Beam barrage."},
    "Spirit Ball (Sokidan)": {"kind": "ki", "power": 1.85, "ki_cost": 40, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 55, "spd": 52}, "desc": "Remote-controlled homing sphere of ki."},
    "Special Beam Cannon (Makankosappo)": {"kind": "ki", "power": 2.60, "ki_cost": 64, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 110, "spd": 95}, "desc": "Piercing spiral drill beam that ignores guard."},
    "Hellzone Grenade": {"kind": "ki", "power": 2.50, "ki_cost": 60, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 105, "spd": 90}, "desc": "Surrounds enemy with floating orbs before converging."},
    "Light Grenade": {"kind": "ki", "power": 2.70, "ki_cost": 70, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 120, "str": 100}, "desc": "High-impact twin-palm Namekian energy blast."},
    "Masenko": {"kind": "ki", "power": 1.70, "ki_cost": 36, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 50, "str": 45}, "desc": "Forehead-charged golden ki wave."},
    "Galick Gun": {"kind": "ki", "power": 1.90, "ki_cost": 40, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 80, "str": 85}, "desc": "High-density violet Saiyan royal beam."},
    "Big Bang Attack": {"kind": "ki", "power": 4.65, "ki_cost": 84, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 125, "str": 130}, "desc": "Compact, high-impact spherical ki detonation."},
    "Final Flash": {"kind": "ki", "power": 3.30, "ki_cost": 88, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 210, "str": 210, "vit": 175}, "desc": "Colossal twin-palm golden energy torrent."},
    "Final Explosion (Atonement)": {"kind": "ki", "power": 4.20, "ki_cost": 120, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 260, "vit": 260, "str": 240}, "desc": "All-out bio-electric detonation."},
    "Dirty Fireworks": {"kind": "ki", "power": 1.60, "ki_cost": 32, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 65, "spd": 75}, "desc": "Two-finger point-blank explosive detonation."},
    "Lucora Gun": {"kind": "ki", "power": 2.05, "ki_cost": 44, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 90, "spd": 95}, "desc": "Relentless rapid-fire ki bolt barrage."},
    "Burning Attack": {"kind": "ki", "power": 2.15, "ki_cost": 48, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 88, "spd": 92}, "desc": "Rapid hand-sign blinding flame sphere."},
    "Finish Buster": {"kind": "ki", "power": 2.55, "ki_cost": 64, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 115, "str": 110}, "desc": "Overhead solar sphere slammed into the target."},
    "Heat Dome Attack": {"kind": "ki", "power": 3.10, "ki_cost": 76, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 150, "str": 145}, "desc": "Upward dome eruption that vaporizes targets."},
    "Spirit Bomb (Genki Dama)": {"kind": "ki", "power": 3.80, "ki_cost": 100, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 140, "vit": 120}, "desc": "Sphere of gathered energy from all living things."},
    "Super Spirit Bomb": {"kind": "ki", "power": 4.50, "ki_cost": 130, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 210, "vit": 180, "str": 160}, "desc": "Colossal planetary Spirit Bomb finisher."},
    "Death Beam": {"kind": "ki", "power": 1.85, "ki_cost": 36, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 120, "spd": 125}, "desc": "High-speed fingertip piercing laser."},
    "Death Ball": {"kind": "ki", "power": 3.15, "ki_cost": 80, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 185, "str": 165}, "desc": "Planet-cracking dark energy sphere."},
    "Supernova": {"kind": "ki", "power": 3.65, "ki_cost": 104, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 225, "str": 190}, "desc": "Massive star-like miniature sun detonation."},
    "Death Saucer": {"kind": "ki", "power": 2.15, "ki_cost": 48, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 135, "spd": 135}, "desc": "Dual homing razor energy discs."},
    "Eraser Cannon": {"kind": "ki", "power": 2.85, "ki_cost": 72, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 170, "str": 175, "vit": 160}, "desc": "Brutal emerald energy sphere."},
    "Gigantic Meteor": {"kind": "ki", "power": 3.60, "ki_cost": 96, "stam_cost": 0, "ki_regen": 0, "req": {"str": 230, "ki": 215, "vit": 200}, "desc": "Crushing berserker energy meteor."},
    "Soul Punisher (Stardust Breaker)": {"kind": "ki", "power": 3.50, "ki_cost": 92, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 220, "spd": 210}, "desc": "Rainbow prism orb that purifies evil ki."},
    "Big Bang Kamehameha": {"kind": "ki", "power": 5.25, "ki_cost": 124, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 245, "str": 235, "spd": 220}, "desc": "Fused beam-sphere devastation."},
    "Final Kamehameha": {"kind": "ki", "power": 4.00, "ki_cost": 112, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 255, "str": 245, "spd": 230}, "desc": "Ultimate fused golden-blue beam clash move."},
    "Vanishing Ball": {"kind": "ki", "power": 3.45, "ki_cost": 88, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 210, "str": 195}, "desc": "Compressed planet-buster pink energy sphere."},
    "Human Extinction Attack": {"kind": "ki", "power": 3.50, "ki_cost": 92, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 215, "spd": 200}, "desc": "Rains homing ki bolts across the battlefield."},
    "Super Ghost Kamikaze Attack": {"kind": "ki", "power": 2.80, "ki_cost": 60, "stam_cost": 0, "ki_regen": 0, "req": {"ki": 130, "spd": 125}, "desc": "Exploding phantom ki ghosts."},
}

ITEMS_DB = {
    "dragon_radar": {"name": "Capsule Dragon Radar", "category": "key", "price": 25000, "desc": "Precision radar (25,000 Zeni). Right-click to locate Dragon Balls."},
    "saibaman_seed": {"name": "Saibaman Seed (PL 1,200)", "category": "consumable", "price": 2500, "desc": "Right-click to plant a Saibaman sparring/battle seed."},
    "senzu_bean": {"name": "Senzu Bean", "category": "consumable", "price": 1500, "desc": "Right-click to restore HP, Ki, Stamina, Hunger, Thirst, Fatigue & clear injuries."},
    "monster_meat": {"name": "Wild Beast Meat", "category": "food", "hunger": 45, "xp_bonus": 0.20, "stat_buff": ("str", 2), "price": 240, "desc": "Dropped by monsters/animals. Right-click to Eat or sell to vendors."},
    "scouter_t1": {"name": "Scouter Mk.I (Max PL 5,000)", "category": "scouter", "max_scan": 5000, "price": 1200, "desc": "Right-click to equip/unequip. Scans up to 5,000 PL."},
    "scouter_t2": {"name": "Scouter Mk.II (Max PL 100,000)", "category": "scouter", "max_scan": 100000, "price": 8000, "desc": "Right-click to equip/unequip. Scans up to 100,000 PL."},
    "scouter_t3": {"name": "Scouter Elite (Max PL 10,000,000)", "category": "scouter", "max_scan": 10000000, "price": 50000, "desc": "Right-click to equip/unequip. Scans up to 10,000,000 PL."},
    # Expanded Weighted Clothing & Gear
    "weighted_wristbands_20": {"name": "Weighted Wristbands (20kg)", "category": "weights", "weight_kg": 20, "price": 300, "desc": "Right-click to equip/unequip. Light 20kg martial wristbands."},
    "weighted_boots_40": {"name": "Weighted Training Boots (40kg)", "category": "weights", "weight_kg": 40, "price": 550, "desc": "Right-click to equip/unequip. Heavy 40kg iron-soled boots."},
    "turtle_shell_20": {"name": "Roshi's Turtle Shell (20kg)", "category": "weights", "weight_kg": 20, "price": 450, "desc": "Right-click to equip/unequip. Classic 20kg Kame School shell."},
    "turtle_shell_40": {"name": "Heavy Turtle Shell (40kg)", "category": "weights", "weight_kg": 40, "price": 900, "desc": "Right-click to equip/unequip. Dense 40kg Master Roshi shell."},
    "weighted_shirt_100": {"name": "Weighted Blue Undershirt (100kg)", "category": "weights", "weight_kg": 100, "price": 1200, "desc": "Right-click to equip/unequip. 100kg Goku-style weighted undershirt."},
    "piccolo_cape_turban": {"name": "Piccolo's Weighted Cape & Turban (250kg)", "category": "weights", "weight_kg": 250, "price": 1800, "desc": "Right-click to equip/unequip. 250kg weighted cape & turban."},
    "weighted_gi": {"name": "Weighted Training Gi (500kg)", "category": "weights", "weight_kg": 500, "price": 2500, "desc": "Right-click to equip/unequip. 500kg weighted gi & wristbands."},
    "king_kai_gi_1000": {"name": "King Kai's Weighted Gi (1,000kg)", "category": "weights", "weight_kg": 1000, "price": 5500, "desc": "Right-click to equip/unequip. 1,000kg enchanted Kai symbol gi."},
    "heavy_weights": {"name": "Heavy Saiyan Weights (2,500kg)", "category": "weights", "weight_kg": 2500, "price": 12000, "desc": "Right-click to equip/unequip. Crushing 2,500kg training weights."},
    "grand_kai_weights_10000": {"name": "Grand Kai's 10-Ton Weights (10,000kg)", "category": "weights", "weight_kg": 10000, "price": 45000, "desc": "Right-click to equip/unequip. Colossal 10,000kg limb weights."},
    "weighted_gear_5000": {"name":"Elite Weighted Training Set (5,000kg)","category":"weights","weight_kg":5000,"price":26000,"desc":"A balanced 5,000kg set of limb, torso, and boot weights for advanced gravity conditioning."},
    "weighted_gear_20000": {"name":"Kaioken Resistance Weights (20,000kg)","category":"weights","weight_kg":20000,"price":85000,"desc":"An extreme 20,000kg weighted training set intended for elite fighters."},
    "weighted_gear_50000": {"name":"Destroyer-Class Weighted Regalia (50,000kg)","category":"weights","weight_kg":50000,"price":180000,"desc":"A legendary 50,000kg weighted regalia that severely taxes movement until mastered."},
    # Invasion Boss Drops (Decent Equipment)
    "invader_battle_armor": {"name": "Elite Invader Battle Armor (800kg)", "category": "weights", "weight_kg": 800, "price": 9500, "desc": "Dropped by Invasion Bosses! Reinforced 800kg combat armor."},
    "invader_overlord_cape": {"name": "Galactic Overlord Cloak (3,500kg)", "category": "weights", "weight_kg": 3500, "price": 24000, "desc": "Dropped by Invasion Bosses! Dense 3,500kg warlord cloak."},
    "invader_omega_scouter": {"name": "Omega Tactical Scouter (Max PL 50,000,000)", "category": "scouter", "max_scan": 50000000, "price": 35000, "desc": "Dropped by Invasion Bosses! High-output tactical scouter."},
    "nimbus_cloud": {"name": "Flying Nimbus (Kinto-un)", "category": "mount", "price": 0, "desc": "Right-click to mount/dismount. Allows effortless travel to elevated locations."},
    "gravitron_t1": {"name": "Gravitron Tier 1 (Up to 100xG)", "category": "gravitron", "max_g": 100, "price": 25000, "desc": "Right-click to install in your House/Mansion or Spaceship."},
    "gravitron_t2": {"name": "Gravitron Tier 2 (Up to 300xG)", "category": "gravitron", "max_g": 300, "price": 90000, "desc": "Right-click to install in your House/Mansion or Spaceship."},
    "gravitron_t3": {"name": "Gravitron Tier 3 (Up to 500xG)", "category": "gravitron", "max_g": 500, "price": 250000, "desc": "Right-click to install in your House/Mansion or Spaceship."},
    # Food Items
    "ramen_bowl": {"name": "Chichi's Mega Ramen Bowl", "category": "food", "hunger": 40, "xp_bonus": 0.15, "stat_buff": ("ki", 2), "price": 140, "desc": "Eat: +40 Hunger, +2 KI, +15% XP rate."},
    "dino_steak": {"name": "Roasted Dinosaur Tail Steak", "category": "food", "hunger": 70, "xp_bonus": 0.30, "stat_buff": ("str", 3), "price": 380, "desc": "Eat: +70 Hunger, +3 STR, +30% XP rate."},
    "senbei_rice_cake": {"name": "Sweet Senbei Rice Crackers", "category": "food", "hunger": 20, "xp_bonus": 0.10, "stat_buff": ("spd", 2), "price": 90, "desc": "Eat: +20 Hunger, +2 SPD, +10% XP rate."},
    "gyoza_platter": {"name": "Pan-Seared Gyoza Platter", "category": "food", "hunger": 48, "xp_bonus": 0.18, "stat_buff": ("spd", 2), "price": 175, "desc": "Eat: +48 Hunger, +2 SPD, +18% XP rate."},
    "katsudon_bowl": {"name": "Crispy Katsudon Rice Bowl", "category": "food", "hunger": 55, "xp_bonus": 0.22, "stat_buff": ("vit", 2), "price": 220, "desc": "Eat: +55 Hunger, +2 VIT, +22% XP rate."},
    "saiyan_feast_roast": {"name": "Saiyan Royal Roast Platter", "category": "food", "hunger": 85, "xp_bonus": 0.35, "stat_buff": ("str", 4), "price": 520, "desc": "Eat: +85 Hunger, +4 STR, +35% XP rate."},
    "ajissa_herb_stew": {"name": "Namekian Ajissa Herb Stew", "category": "food", "hunger": 52, "thirst": 15, "xp_bonus": 0.20, "stat_buff": ("ki", 3), "price": 210, "desc": "Eat: +52 Hunger, +15 Thirst, +3 KI, +20% XP rate."},
    "cloud_berry_tart": {"name": "Lookout Cloud-Berry Tart", "category": "food", "hunger": 30, "xp_bonus": 0.16, "stat_buff": ("ki", 2), "price": 150, "desc": "Eat: +30 Hunger, +2 KI, +16% XP rate."},
    "grilled_wyvern_ribs": {"name": "Charred Wyvern Ribs", "category": "food", "hunger": 75, "xp_bonus": 0.28, "stat_buff": ("vit", 3), "price": 410, "desc": "Eat: +75 Hunger, +3 VIT, +28% XP rate."},
    # Drink Items
    "namek_water": {"name": "Namekian Crystal Spring Water", "category": "drink", "thirst": 50, "xp_bonus": 0.15, "stat_buff": ("vit", 2), "price": 85, "desc": "Drink: +50 Thirst, +2 VIT, +15% XP rate."},
    "capsule_soda": {"name": "Capsule Corp Fizz Soda", "category": "drink", "thirst": 65, "xp_bonus": 0.25, "stat_buff": ("spd", 2), "price": 160, "desc": "Drink: +65 Thirst, +2 SPD, +25% XP rate."},
    "korin_tea": {"name": "Korin's Sacred Cloud Tea", "category": "drink", "thirst": 35, "xp_bonus": 0.25, "stat_buff": ("ki", 3), "price": 240, "desc": "Drink: +35 Thirst, +3 KI, +25% XP rate."},
    "matcha_tonic": {"name": "Dojo Matcha Stamina Tonic", "category": "drink", "thirst": 55, "xp_bonus": 0.20, "stat_buff": ("str", 2), "price": 175, "desc": "Drink: +55 Thirst, +2 STR, +20% XP rate."},
    "fruit_nectar": {"name": "Tropical Sun-Fruit Nectar", "category": "drink", "thirst": 72, "xp_bonus": 0.22, "stat_buff": ("vit", 2), "price": 195, "desc": "Drink: +72 Thirst, +2 VIT, +22% XP rate."},
    "spirit_infusion": {"name": "Yardrat Spirit Dew Infusion", "category": "drink", "thirst": 60, "xp_bonus": 0.30, "stat_buff": ("ki", 4), "price": 310, "desc": "Drink: +60 Thirst, +4 KI, +30% XP rate."},
    "electrolyte_brew": {"name": "Gravity Surge Electrolyte Brew", "category": "drink", "thirst": 80, "xp_bonus": 0.28, "stat_buff": ("spd", 3), "price": 265, "desc": "Drink: +80 Thirst, +3 SPD, +28% XP rate."},
    "potara_pair": {"name": "Potara Earrings Pair", "category": "fusion", "price": 30000, "desc": "Right-click to equip for Potara Fusion."},
}

for _i in range(1, 8):
    ITEMS_DB[f"earth_db_{_i}"] = {
        "name": f"Earth Dragon Ball ({_i}-Star)",
        "category": "dragonball",
        "db_set": "earth",
        "star": _i,
        "price": 0,
        "desc": f"Mystical orange crystal orb with {_i} red star(s). Collect all 7 to summon Shenron!",
    }
    ITEMS_DB[f"namek_db_{_i}"] = {
        "name": f"Namekian Dragon Ball ({_i}-Star)",
        "category": "dragonball",
        "db_set": "namek",
        "star": _i,
        "price": 0,
        "desc": f"Giant Namekian Dragon Ball with {_i} star(s). Collect all 7 to summon Porunga!",
    }

# Tiered storage furniture and gravitrons
for _tier, _slots, _price in ((1,20,5000),(2,50,14000),(3,100,35000),(4,200,80000)):
    _key=f"storage_box_t{_tier}"
    ITEMS_DB[_key]={"name":f"Capsule Storage Box Tier {_tier}","category":"furniture","has_bed":False,"comfort":0,"storage_capacity":_slots,"price":_price,"desc":f"Secure home storage with {_slots} item-stack slots. Place in your home to access stored inventory."}
for _g in (100,200,300,400,500,600,700,800,1000):
    _key=f"gravitron_{_g}"
    if _key not in ITEMS_DB:
        ITEMS_DB[_key]={"name":f"Gravitron {_g}xG","category":"gravitron","max_g":_g,"price":int(_g*900),"desc":f"Adjustable artificial gravity from 2xG to {_g}xG. Install in a home or ship."}

RARITY_COLORS={"Common":"#4ade80","Uncommon":"#60a5fa","Epic":"#c084fc","Legendary":"#fb923c"}
def item_rarity(item):
    cat=item.get("category", "item")
    if cat in ("dragonball",): return "Legendary"
    if cat in ("key", "fusion"): return "Epic"
    if cat in ("armor", "gravitron", "weights"): return "Uncommon" if int(item.get("armor_tier",1))<10 else "Epic"
    if item.get("storage_capacity",0)>=100: return "Epic"
    if item.get("price",0)>=50000: return "Legendary"
    if item.get("price",0)>=10000: return "Epic"
    if item.get("price",0)>=1500: return "Uncommon"
    return "Common"

FOOD_AND_DRINK_KEYS = [k for k, v in ITEMS_DB.items() if v.get("category") in ("food", "drink")]

FURNITURE_SPECS = [
    ("bed_item", "Hyper-Sleep Pod Bed", True, 35, 4200, "Enables Sleep/Rest recovery in your home (+45 Fatigue)."),
    ("futon_bed", "Turtle School Tatami Futon", True, 25, 2200, "Enables Rest recovery in your home (+35 Fatigue)."),
    ("royal_canopy_bed", "Capsule Royal Canopy Bed", True, 50, 14000, "Luxury bed! Enables Rest recovery (+60 Fatigue)."),
    ("healing_pod", "Capsule Corp Medical Healing Pod", True, 75, 28000, "Liquid regeneration tank! Counts as a bed (+80 Fatigue)."),
    ("frieza_med_pod", "Frieza Force Rejuvenation Chamber", True, 80, 32000, "Suspension recovery chamber (+85 Fatigue)."),
    ("hot_tub_item", "Cedar Soaking Tub", True, 32, 8500, "Warm soaking tub that counts as a bed (+45 Fatigue). It can also be used for bathing and Hygiene recovery when installed in an owned home."),
    ("saiyan_bunk", "Saiyan Pod Bunk", True, 28, 5200, "Compact space-pod berth (+40 Fatigue)."),
    ("cloud_hammock", "Nimble Cloud Hammock", True, 30, 6800, "Soft floating rest hammock (+42 Fatigue)."),
    ("sofa_item", "Capsule Lounge Sofa", False, 15, 1500, "Plush lounge sofa."),
    ("leather_sectional", "West City Executive Sectional", False, 28, 5500, "Wide modern sectional couch."),
    ("training_dummy", "Battle Sparring Dummy", False, 20, 6500, "Reinforced ki-resistant sparring dummy."),
    ("turtle_shell_rack", "Kame House Weighted Shell Rack", False, 24, 4200, "Heavy weighted shells."),
    ("sacred_water_urn", "Korin's Sacred Water Urn", False, 34, 9000, "Ornate sacred water urn."),
    ("z_sword_pedestal", "Kaioshin Z-Sword Pedestal", False, 48, 24000, "Ancient Kai stone pedestal."),
    ("mini_rosat_door", "Hyperbolic Time Chamber Doorway", False, 90, 120000, "Time-chamber replica doorway."),
    ("dining_table", "Saiyan Feast Dining Table", False, 22, 4800, "Oversized dining table."),
    ("banquet_table", "Goku-Sized Royal Banquet Table", False, 38, 11000, "Massive feast banquet table."),
    ("cooking_hearth", "Capsule Campfire & Roasting Spit", False, 20, 2600, "Roasting hearth for meat."),
    ("auto_chef_kitchen", "Capsule Corp Auto-Chef Kitchen", False, 45, 18000, "Automated gourmet kitchen unit."),
    ("ajissa_tea_table", "Namekian Ajissa Tea Station", False, 26, 3800, "Carved ajissa tea table."),
    ("bookshelf_item", "Martial Scrolls Bookshelf", False, 18, 3200, "Shelves of martial manuals."),
    ("roshi_magazine_rack", "Roshi's Island Magazine Rack", False, 16, 1900, "Eclectic magazine rack."),
    ("arcade_cab", "Capsule Arcade Cabinet", False, 24, 7200, "Retro arcade fighter cabinet."),
    ("trophy_case", "Budokai Champion Trophy Case", False, 26, 9500, "Tournament trophy display case."),
    ("holo_map_table", "Galactic Star Map Table", False, 30, 15000, "Holographic star chart table."),
    ("cc_supercomputer", "Capsule Corp Analysis Supercomputer", False, 42, 22000, "High-speed analytical mainframe."),
    ("dragon_ball_altar", "7-Star Dragon Ball Pedestal", False, 55, 30000, "Ceremonial Dragon Ball altar."),
    ("ajissa_bonsai", "Namekian Ajissa Bonsai Tree", False, 22, 2900, "Namekian bonsai sapling."),
    ("lookout_pillars", "Kami's Lookout Marble Pillars", False, 46, 19500, "Sacred white marble columns."),
    ("arm_wrestling_table", "Heavy Arm-Wrestling Table", False, 18, 3100, "Reinforced strength test table."),
    ("punch_machine", "Budokai Punching Power Machine", False, 25, 8800, "Arcade power-punch meter."),
    ("ki_sensor_console", "Ki Wave Calibration Console", False, 32, 13500, "Energy output diagnostic desk."),
    ("gravity_plate_mat", "Weighted Floor Mat", False, 20, 3600, "High-density floor mat."),
    ("namek_stool", "Namekian Carved Stool", False, 14, 1400, "Simple Namekian wooden stool."),
    ("capsule_fridge", "Capsule Corp Mega Fridge", False, 24, 6200, "High-capacity food cooler."),
    ("saiyan_banner", "Royal Saiyan Crest Banner", False, 19, 3400, "Hanging crimson & gold banner."),
    ("capsule_lamp", "Holo-Orb Floor Lamp", False, 15, 1800, "Soft glowing orb lamp."),
    ("zen_rock_garden", "Lookout Miniature Rock Garden", False, 28, 7600, "Raked sand & stone garden."),
    ("frieza_throne", "Hover-Pod Command Chair", False, 44, 21000, "Command throne chair."),
    ("weapon_rack", "Z-Fighter Training Rack", False, 23, 5400, "Bo staffs & weighted poles rack."),
    ("radio_receiver", "Scouter Relay Receiver", False, 21, 4900, "Long-range comms receiver."),
    ("herb_planter", "Senzu Herb Planter Box", False, 27, 8200, "Planter box for herbs."),
    ("crystal_chandelier", "West City Crystal Chandelier", False, 36, 16500, "Sparkling ceiling chandelier."),
    ("tatami_mat_set", "Dojo Tatami Mat Set", False, 17, 2500, "Woven tatami training mats."),
    ("iron_anvil", "Forging Anvil", False, 24, 5900, "Heavy blacksmith anvil."),
    ("strategy_board", "Tactical Battle Board", False, 22, 4600, "War room strategy board."),
    ("tea_kettle_set", "Ceremonial Tea Set", False, 16, 2100, "Porcelain tea kettle & cups."),
    ("ssj_statue", "Golden Warrior Bust", False, 35, 17500, "Sculpted golden warrior bust."),
    ("cloud_rug", "Fluffy Cloud Area Rug", False, 20, 3300, "Plush cloud-patterned rug."),
    ("holo_tv", "Capsule Holo-Screen TV", False, 30, 12500, "Widescreen holographic display."),
    ("med_cabinet", "First-Aid & Bandage Cabinet", False, 22, 4100, "Medical supply cabinet."),
    ("kai_bell", "Sacred Temple Bell", False, 33, 14200, "Resonant temple bell."),
    ("star_globe", "Universe Map Globe", False, 29, 11800, "Rotating celestial globe."),
    ("workout_bench", "Heavy Press Bench", False, 25, 6700, "Reinforced weight bench."),
]

for _fk, _fn, _fbed, _fcomf, _fpr, _fdesc in FURNITURE_SPECS:
    ITEMS_DB[_fk] = {
        "name": _fn,
        "category": "furniture",
        "has_bed": _fbed,
        "comfort": _fcomf,
        "price": _fpr,
        "desc": _fdesc,
    }

# Wearable undergarments; these sit beneath armor and are not damaged while protected.
UNDERWEAR_CATALOG = {
    "underwear_m_boxers": ("Classic Cotton Boxers", "A comfortable pair of tailored cotton boxers with a soft waistband.", 90, "underwear", ["Male","Neuter"]),
    "underwear_m_briefs": ("Athletic Briefs", "Close-fitting athletic briefs designed for unrestricted movement.", 85, "underwear", ["Male","Neuter"]),
    "underwear_m_trunks": ("Combat Trunks", "Reinforced stretch trunks with a low-profile athletic cut.", 120, "underwear", ["Male","Neuter"]),
    "underwear_m_loincloth": ("Traditional Martial Loincloth", "A simple, wrapped training loincloth secured with a woven sash.", 70, "underwear", ["Male","Neuter"]),
    "underwear_m_silk": ("Silk Lounge Shorts", "Lightweight silk shorts with a smooth finish and relaxed fit.", 180, "underwear", ["Male","Neuter"]),
    "underwear_m_thermal": ("Thermal Compression Shorts", "A snug insulating layer for cold worlds and high-altitude training.", 160, "underwear", ["Male","Neuter"]),
    "underwear_m_seamless": ("Seamless Performance Briefs", "Minimal-seam performance fabric that moves comfortably beneath armor.", 150, "underwear", ["Male","Neuter"]),
    "underwear_m_striped": ("Striped Cotton Boxers", "Soft boxers patterned with understated vertical stripes.", 100, "underwear", ["Male","Neuter"]),
    "underwear_m_bamboo": ("Bamboo-Fiber Shorts", "Breathable bamboo-fiber shorts with a naturally soft texture.", 130, "underwear", ["Male","Neuter"]),
    "underwear_m_sport": ("High-Impact Sports Briefs", "Supportive training underwear intended for strenuous combat drills.", 170, "underwear", ["Male","Neuter"]),
    "underwear_m_yardrat": ("Yardratian Meditation Wrap", "A loose, breathable under-wrap favored by Yardratian meditators.", 140, "underwear", ["Male","Neuter"]),
    "underwear_m_saiyan": ("Saiyan Utility Liner", "A durable, flexible underlayer designed to sit beneath battle armor.", 220, "underwear", ["Male","Neuter"]),
}
for _key, (_name, _desc, _price, _slot, _genders) in UNDERWEAR_CATALOG.items():
    ITEMS_DB[_key] = {"name":_name,"category":"underwear","price":_price,"desc":_desc,"wear_desc":_desc,"equipment_slot":_slot,"allowed_genders":_genders}

FEMALE_UNDERWEAR_CATALOG = {
    "underwear_f_briefs": ("Soft Cotton Briefs", "Soft cotton briefs with a comfortable, everyday fit."),
    "underwear_f_bikini": ("Classic Bikini Briefs", "A classic mid-rise bikini cut in smooth, breathable fabric."),
    "underwear_f_hipster": ("Lace-Trim Hipsters", "Comfortable hipster briefs finished with a delicate lace trim."),
    "underwear_f_seamless": ("Seamless Briefs", "A smooth, seamless design that sits discreetly beneath armor."),
    "underwear_f_highwaist": ("High-Waisted Briefs", "A supportive high-waisted silhouette with a soft finish."),
    "underwear_f_silk": ("Silk Tap Pants", "Flowing silk tap pants with a refined, lightweight drape."),
    "underwear_f_sport": ("Athletic Boyshorts", "Flexible athletic boyshorts made for demanding training."),
    "underwear_f_ribbon": ("Ribbon-Trim Briefs", "A delicate brief with ribbon accents and a comfortable lining."),
    "underwear_f_lace": ("Lace Briefs", "Fine lace detailing over a soft, fully lined fabric."),
    "underwear_f_satin": ("Satin Shorts", "Smooth satin shorts with a relaxed, elegant cut."),
    "underwear_f_mesh": ("Embroidered Mesh Briefs", "Light mesh with embroidered detailing and a soft lining."),
    "underwear_f_thermal": ("Thermal Base Shorts", "A warm, flexible underlayer for cold-weather travel."),
    "underwear_f_yardrat": ("Yardratian Wrap Shorts", "A loose wrap-inspired undergarment with a soft woven texture."),
    "underwear_f_saiyan": ("Saiyan Training Shorts", "A durable stretch underlayer designed for combat movement."),
    "underwear_f_royal": ("Royal Brocade Briefs", "A richly woven garment with subtle brocade accents."),
    "underwear_f_lingerie_1": ("Crimson Lace Lingerie", "A coordinated crimson lace set with soft lining and fine floral detail."),
    "underwear_f_lingerie_2": ("Midnight Satin Lingerie", "A coordinated midnight satin set with delicate trim."),
    "underwear_f_lingerie_3": ("Ivory Ribbon Lingerie", "An ivory set finished with small ribbon accents and smooth fabric."),
    "underwear_f_lingerie_4": ("Rose Petal Lingerie", "A rose-toned coordinated set with fine lace edging."),
    "underwear_f_lingerie_5": ("Violet Embroidered Lingerie", "A violet set with understated embroidered floral patterns."),
    "underwear_f_lingerie_6": ("Celestial Silk Lingerie", "A soft silk set with subtle star-like stitching."),
    "underwear_f_lingerie_7": ("Black Orchid Lingerie", "A black coordinated set with orchid-inspired lace detailing."),
    "underwear_f_lingerie_8": ("Pearl Satin Lingerie", "A pearl-white satin set with a smooth, luminous finish."),
}
for _i, (_key, (_name, _desc)) in enumerate(FEMALE_UNDERWEAR_CATALOG.items()):
    _cat = "bra" if _key.endswith("lingerie_1") else "underwear"
    ITEMS_DB[_key] = {"name":_name,"category":"underwear","price":220+_i*12,"desc":_desc,"wear_desc":_desc,"equipment_slot":"underwear","allowed_genders":["Female"]}
    if _key.startswith("underwear_f_lingerie_"):
        ITEMS_DB[_key+"_bra"] = {"name":_name+" — Bra","category":"underwear","price":180+_i*10,"desc":_desc,"wear_desc":_desc,"equipment_slot":"bra","allowed_genders":["Female"]}
for _key, (_name, _desc) in {
    "bra_f_cotton":("Cotton Support Bra","A soft, supportive cotton bra for everyday comfort."),
    "bra_f_sport":("Athletic Sports Bra","A secure sports bra designed for high-impact movement."),
    "bra_f_lace":("Lace-Trim Bra","A lined bra with fine lace trim and adjustable straps."),
    "bra_f_satin":("Satin Balconette Bra","A satin balconette design with a structured, supportive fit."),
    "bra_f_seamless":("Seamless Training Bra","A smooth, low-profile bra designed to sit beneath armor."),
}.items():
    ITEMS_DB[_key]={"name":_name,"category":"underwear","price":170,"desc":_desc,"wear_desc":_desc,"equipment_slot":"bra","allowed_genders":["Female"]}


# Tiered armor catalog: five styles x twenty tiers x four equipment slots.
ARMOR_SETS = {
    "saiyan": ("Saiyan Battle Armor", "Saiyan combat plating", 1.00),
    "gi": ("Martial Artist Gi", "Reinforced martial-arts gi", 0.82),
    "capsule": ("Capsule Corp Armor", "Advanced Capsule Corp defensive suit", 1.08),
    "yardrat": ("Yardrat Spirit Garb", "Spirit-woven Yardratian armor", 0.90),
    "kai": ("Kai Armor", "Divine Kai protective vestments", 1.15),
}
ARMOR_SLOTS = {"torso": "Chestplate", "feet": "Boots", "hands": "Wrist Guards", "head": "Battle Visor"}
ARMOR_TIER_TITLES = [
    "Recruit", "Cadet", "Veteran", "Vanguard", "Elite", "Champion", "Master", "Ascendant", "Royal", "Legendary",
    "Apex", "Conqueror", "Dreadnought", "Warlord", "Overlord", "Paragon", "Exalted", "Mythic", "Divine", " transcendent".strip(),
]
ARMOR_ITEM_KEYS = {key: [] for key in ARMOR_SETS}
for _set_key, (_set_name, _set_desc, _set_factor) in ARMOR_SETS.items():
    for _tier in range(1, 21):
        for _slot_key, _slot_name in ARMOR_SLOTS.items():
            _item_key = f"armor_{_set_key}_t{_tier:02d}_{_slot_key}"
            _defense = max(1, int(round(_tier * 9 * _set_factor)))
            _durability = 90 + _tier * 18
            _tier_title = ARMOR_TIER_TITLES[_tier-1]
            ITEMS_DB[_item_key] = {
                "name": f"{_tier_title} {_set_name} {_slot_name}",
                "category": "armor", "armor_set": _set_key, "armor_tier": _tier,
                "armor_slot": _slot_key, "armor_defense": _defense,
                "durability": _durability,
                "price": int(650 * (_tier ** 1.72) * _set_factor),
                "desc": f"{_tier_title} {_set_name} {_slot_name}. Tier {_tier}/20; defense {_defense}; durability {_durability}. Absorbs incoming damage and wears down in combat.",
            }
            ARMOR_ITEM_KEYS[_set_key].append(_item_key)


HOUSING_LIMITS = {
    "apartment": {"name": "Apartment", "max_furniture": 6, "allows_gravitron": True},
    "house": {"name": "Neighborhood House", "max_furniture": 12, "allows_gravitron": True},
    "mansion": {"name": "Neighborhood Mansion", "max_furniture": 35, "allows_gravitron": True},
}

SHIPS = {
    "saibapod": {"name": "Saiyan Attack Pod", "speed_mult": 1.0, "travel_sec": 45, "price": 12000, "desc": "Compact round pod (12,000 Zeni; 45s flight)."},
    "capsule_cruiser": {"name": "Capsule Corp Cruiser", "speed_mult": 2.0, "travel_sec": 25, "price": 45000, "desc": "Fast twin-thruster ship (45,000 Zeni; 25s flight)."},
    "namek_starship": {"name": "Namekian Star Vessel", "speed_mult": 3.5, "travel_sec": 15, "price": 120000, "desc": "Sleek deep-space craft (120,000 Zeni; 15s flight)."},
    "z_interceptor": {"name": "Z-Warp Interceptor", "speed_mult": 6.0, "travel_sec": 8, "price": 300000, "desc": "High-speed cosmic interceptor (300,000 Zeni; 8s flight)."},
}

PLANETS = {
    "Earth": {
        "is_otherworld": False,
        "gravity": 1.0,
        "has_dragonballs": "earth",
        "areas": {
            "West City": {
                "kind": "city",
                "can_train": False,
                "has_bed": False,
                "base_desc": "Bustling metropolis home to Capsule Corp, Apartment Complex, Neighborhoods, and shopping.",
                "sub_areas": ["Capsule Corp HQ", "West City Apartment Complex", "West City Neighborhood"],
                "npcs": ["West City Furniture Vendor", "West City Diner Chef", "West City Starship Dealer", "Capsule Street Thug", "West City Citizen"],
            },
            "Roshi's Island (Kame House)": {
                "kind": "training",
                "can_train": True,
                "has_bed": True,
                "base_desc": "Secluded tropical island training sanctuary home to Master Roshi and Kame House.",
                "sub_areas": ["Kame House Interior", "Kame Island Training Yard"],
                "npcs": ["Master Roshi", "Turtle", "Island Crab"],
            },
            "Grasslands": {
                "kind": "wilderness",
                "can_train": True,
                "has_bed": False,
                "is_monster": True,
                "base_desc": "Sweeping emerald grasslands with starter/mid-tier beasts and Raditz Saga encounters.",
                "sub_areas": ["Meadow Training Clearing"],
                "npcs": ["Grassland Wolf", "Field Boar", "Roaming Bandit", "Meadow Fox"],
            },
            "Rocky Mountains": {
                "kind": "wilderness",
                "can_train": True,
                "has_bed": False,
                "is_monster": True,
                "base_desc": "Jagged peaks and rocky canyons—mid-tier beasts and the staging ground for the Saiyan Saga.",
                "sub_areas": ["High Ridge Training Crag"],
                "npcs": ["Mountain Wyvern", "Stone Golem", "Crag Basilisk", "Cliff Hawk"],
            },
            "Central City": {
                "kind": "city",
                "can_train": False,
                "has_bed": False,
                "base_desc": "Towering capital city filled with arenas, apartments, neighborhoods, and shops.",
                "sub_areas": ["Central City Apartment Complex", "Central City Neighborhood", "Central Gear & Furniture Hall"],
                "npcs": ["Central City Furniture Vendor", "World Tournament Announcer", "Central Bistro Host", "Central Starship Dealer", "Street Brawler", "Central Shopper"],
            },
            "East City": {
                "kind": "city",
                "can_train": False,
                "has_bed": False,
                "base_desc": "Coastal industrial city with lively markets, apartments, neighborhoods, and docks.",
                "sub_areas": ["East City Apartment Complex", "East City Neighborhood"],
                "npcs": ["East City Furniture Vendor", "East City Food Stand", "East City Starship Dealer", "East City Merchant", "Harbor Dockworker", "Red Ribbon Scout", "Port Sailor"],
            },
            "South City": {
                "kind": "city",
                "can_train": False,
                "has_bed": False,
                "base_desc": "Sunlit southern city known for martial dojos, apartments, neighborhoods, and food stalls.",
                "sub_areas": ["South City Apartment Complex", "South City Neighborhood"],
                "npcs": ["South Furniture Maker", "South City Noodle House", "South City Starship Dealer", "Dojo Sensei", "Beachside Vendor", "Dojo Student"],
            },
            "Earth Wilderness (Dino Badlands)": {
                "kind": "wilderness",
                "can_train": True,
                "has_bed": False,
                "is_monster": True,
                "base_desc": "Rugged canyon badlands with graduated beast tiers from young raptors to apex predators.",
                "sub_areas": ["Badlands Training Basin"],
                "npcs": ["Pack Raptor", "Wild Sabertooth", "Red Tyrannosaurus", "Badlands Alpha Beast", "Hermit Survivalist"],
            },
            "Korin Tower": {
                "kind": "tower",
                "can_train": True,
                "has_bed": False,
                "base_desc": "Sky-piercing tower rising above the clouds. Train with Korin or ascend to Kami's Lookout.",
                "sub_areas": ["Tower Summit Training Deck"],
                "npcs": ["Korin", "Yajirobe", "Tower Guardian Cat"],
            },
            "Kami's Lookout": {
                "kind": "sanctuary",
                "can_train": True,
                "has_bed": True,
                "base_desc": "Sacred temple high above Earth containing the Hyperbolic Time Chamber (Cell Saga+).",
                "sub_areas": ["Lookout Chamber Entrance", "Lookout Training Courtyard"],
                "npcs": ["Kami", "Mr. Popo"],
            },
            "Hyperbolic Time Chamber": {
                "kind": "chamber",
                "can_train": True,
                "has_bed": False,
                "requires_saga": 4,
                "base_desc": "Endless white void with 10x gravity and warped time (1 day inside = 1 year IRL).",
                "sub_areas": ["Void Gravity Ring"],
                "npcs": ["Time Chamber Echo"],
            },
        },
    },
    "Namek": {
        "is_otherworld": False,
        "gravity": 1.0,
        "has_dragonballs": "namek",
        "areas": {
            "Guru's Village": {
                "kind": "city",
                "can_train": True,
                "has_bed": False,
                "base_desc": "Emerald plains around Grand Elder Guru's plateau—central battleground of the Frieza Saga.",
                "sub_areas": ["Guru's Plateau", "Guru Village Apartment Complex", "Guru Village Neighborhood", "Guru Village Training Grove"],
                "npcs": ["Namekian Furniture Vendor", "Guru Village Food & Tea Stall", "Namekian Starship Dealer", "Grand Elder Guru", "Nail", "Namekian Artisan", "Frieza Scout (PL 1,500)", "Frieza Trooper (PL 4,200)", "Frieza Elite Commando (PL 9,800)"],
            },
            "Senzu & Herb Settlement": {
                "kind": "city",
                "can_train": True,
                "has_bed": False,
                "base_desc": "Quiet riverside Namekian village with food stalls, starship docks, and Frieza Force raiders.",
                "sub_areas": ["Herb Settlement Apartment Complex", "Herb Settlement Neighborhood", "Riverside Training Clearing"],
                "npcs": ["Namekian Furniture Vendor", "Namekian Starship Dealer", "Elder Moori", "Namekian Woodcrafter", "Namekian Tea Keeper", "Frieza Recon Squad (PL 6,500)"],
            },
            "Namek Wilderness (Ajissa Wastes)": {
                "kind": "wilderness",
                "can_train": True,
                "has_bed": False,
                "is_monster": True,
                "base_desc": "Turquoise seas, jagged stone spires, graduated Namekian fauna, and Frieza squads.",
                "sub_areas": ["Ajissa Training Spires"],
                "npcs": ["Giant Namekian Crab", "Spore Wyvern", "Namekian Swamp Beast", "Frieza Assault Squad (PL 10,000)"],
            },
        },
    },
    "Vegeta": {
        "is_otherworld": False,
        "gravity": 10.0,
        "has_dragonballs": None,
        "areas": {
            "Planet Vegeta Capital": {
                "kind": "city",
                "can_train": True,
                "has_bed": False,
                "base_desc": "Craggy royal citadel under heavy 10x gravity where elite Saiyans gather.",
                "sub_areas": ["Vegeta Apartment Complex", "Vegeta Neighborhood", "Royal Gravity Training Hall"],
                "npcs": ["Saiyan Furniture Vendor", "Saiyan Starship Dealer", "King Vegeta (Echo)", "Saiyan Armory Smith", "Saiyan Ration Vendor", "Arrogant Saiyan Brute"],
            },
            "Saiyan Badlands Wilderness": {
                "kind": "wilderness",
                "can_train": True,
                "has_bed": False,
                "is_monster": True,
                "base_desc": "Scorched rocky wastes under 10x gravity prowled by graduated beasts.",
                "sub_areas": ["Badlands Gravity Training Grounds"],
                "npcs": ["Wild Saibaman", "Pack Wolf-Drake", "Crimson Horned Beast"],
            },
        },
    },
    "Yardrat": {
        "is_otherworld": False,
        "gravity": 1.0,
        "has_dragonballs": None,
        "areas": {
            "Yardrat Spirit Sanctum": {
                "kind": "city",
                "can_train": True,
                "has_bed": False,
                "base_desc": "Serene crystal-lit village where Yardratians meditate on Spirit Control.",
                "sub_areas": ["Yardrat Apartment Complex", "Yardrat Neighborhood", "Spirit Meditation Circle"],
                "npcs": ["Yardrat Furniture Vendor", "Yardrat Spirit Kitchen", "Yardrat Starship Dealer", "Pybara", "Yardrat Supply Elder", "Spirit Sparring Adept"],
            },
            "Yardrat Whispering Woods": {
                "kind": "wilderness",
                "can_train": True,
                "has_bed": False,
                "is_monster": True,
                "base_desc": "Bioluminescent jungle teeming with spirit-charged wildlife.",
                "sub_areas": ["Whispering Woods Training Glade"],
                "npcs": ["Mist Strider", "Luminous Stalker"],
            },
        },
    },
    "Kanassa": {
        "is_otherworld": False,
        "gravity": 1.5,
        "has_dragonballs": None,
        "areas": {
            "Kanassa Cliffside Town": {
                "kind": "city",
                "can_train": True,
                "has_bed": False,
                "base_desc": "Storm-lashed coastal settlement of the Kanassans.",
                "sub_areas": ["Kanassa Apartment Complex", "Kanassa Neighborhood", "Cliffside Wind Training Ledge"],
                "npcs": ["Kanassa Furniture Vendor", "Kanassa Coastal Kitchen", "Kanassa Starship Dealer", "Kanassa Seer", "Kanassa Trader", "Storm Raider"],
            },
            "Kanassa Tempest Wilderness": {
                "kind": "wilderness",
                "can_train": True,
                "has_bed": False,
                "is_monster": True,
                "base_desc": "Thunderous plains and jagged crags swept by static winds.",
                "sub_areas": ["Tempest Ridge Training Ground"],
                "npcs": ["Gale Raptor", "Thunder Horn"],
            },
        },
    },
    "Arlia": {
        "is_otherworld": False,
        "gravity": 1.0,
        "has_dragonballs": None,
        "areas": {
            "Arlia Arena City": {
                "kind": "city",
                "can_train": True,
                "has_bed": False,
                "base_desc": "Colosseum town ruled by harsh local warlords.",
                "sub_areas": ["Arlia Apartment Complex", "Arlia Neighborhood", "Arena Fighter Training Pit"],
                "npcs": ["Arlia Furniture Vendor", "Arlia Pit Mess Hall", "Arlia Starship Dealer", "Arlian Warden", "Arena Provisioner", "Pit Enforcer"],
            },
            "Arlia Ash Wilderness": {
                "kind": "wilderness",
                "can_train": True,
                "has_bed": False,
                "is_monster": True,
                "base_desc": "Volcanic ash flats patrolled by aggressive monsters.",
                "sub_areas": ["Cinder Flats Training Zone"],
                "npcs": ["Cinder Beast", "Magma Crawler"],
            },
        },
    },
    "Conut": {
        "is_otherworld": False,
        "gravity": 1.0,
        "has_dragonballs": None,
        "areas": {
            "Conut Sanctuary Town": {
                "kind": "city",
                "can_train": True,
                "has_bed": False,
                "base_desc": "Peaceful settlement nestled in the valleys of Planet Conut.",
                "sub_areas": ["Conut Apartment Complex", "Conut Neighborhood", "Valley Dojo Training Yard"],
                "npcs": ["Conut Furniture Vendor", "Conut Valley Cafe", "Conut Starship Dealer", "Conut Elder", "Conut Carpenters", "Forest Rogue"],
            },
            "Conut Ancient Wilderness": {
                "kind": "wilderness",
                "can_train": True,
                "has_bed": False,
                "is_monster": True,
                "base_desc": "Dense primeval woods hiding ancient beasts.",
                "sub_areas": ["Ancient Grove Training Clearing"],
                "npcs": ["Shadow Panther", "Elder Treant Beast"],
            },
        },
    },
    "Vampa": {
        "is_otherworld": False,
        "gravity": 1.0,
        "has_dragonballs": None,
        "areas": {
            "Vampa Outpost": {
                "kind": "city",
                "can_train": True,
                "has_bed": False,
                "base_desc": "Harsh frontier camp amidst colossal monster skeletons.",
                "sub_areas": ["Vampa Apartment Complex", "Vampa Neighborhood", "Outpost Survival Training Yard"],
                "npcs": ["Vampa Furniture Vendor", "Vampa Outpost Mess", "Vampa Starship Dealer", "Vampa Scavenger", "Frontier Quartermaster"],
            },
            "Vampa Monster Wastes": {
                "kind": "wilderness",
                "can_train": True,
                "has_bed": False,
                "is_monster": True,
                "base_desc": "Extreme survival wilderness swarming with graduated beasts up to apex predators.",
                "sub_areas": ["Wastes Bone Training Arena"],
                "npcs": ["Razorback Fiend", "Vampa Leviathan Fang", "Apex Stalker"],
            },
        },
    },
    "Sacred World of the Kais": {
        "is_otherworld": False,
        "gravity": 1.0,
        "has_dragonballs": None,
        "areas": {
            "Kaioshin Temple": {
                "kind": "sanctuary",
                "can_train": True,
                "has_bed": False,
                "base_desc": "Tranquil divine realm orbiting outside the mortal universe.",
                "sub_areas": ["Sacred Kai Court", "Divine Ki Training Terrace"],
                "npcs": ["Supreme Kai", "Kibito"],
            },
            "Kaioshin Meadows Wilderness": {
                "kind": "wilderness",
                "can_train": True,
                "has_bed": False,
                "is_monster": True,
                "base_desc": "Rolling emerald hills and crystal rivers of the Kai realm.",
                "sub_areas": ["Meadows Spirit Training Field"],
                "npcs": ["Golden Stag", "Celestial Guardian Construct"],
            },
        },
    },
    "Otherworld": {
        "is_otherworld": True,
        "gravity": 1.0,
        "has_dragonballs": None,
        "areas": {
            "Check-In Station": {
                "kind": "afterlife",
                "can_train": False,
                "has_bed": False,
                "base_desc": "Towering gates of Otherworld where departed souls are judged by King Yemma.",
                "sub_areas": [],
                "npcs": ["King Yemma", "Afterlife Clerk"],
            },
            "Snake Way": {
                "kind": "afterlife",
                "can_train": True,
                "has_bed": False,
                "base_desc": "Million-kilometer winding road above clouds leading toward King Kai's planet.",
                "sub_areas": ["Snake Way Milepost Training Spot"],
                "npcs": ["Snake Princess (Illusion)", "Lost Soul"],
            },
            "King Kai's Planet": {
                "kind": "afterlife",
                "can_train": True,
                "has_bed": True,
                "base_desc": "Tiny world with 10x gravity where King Kai trains warriors with PL 500+.",
                "sub_areas": ["King Kai's Training Court"],
                "npcs": ["King Kai", "Bubbles", "Gregory"],
            },
            "Heaven": {
                "kind": "afterlife",
                "can_train": False,
                "has_bed": True,
                "base_desc": "Serene paradise of clouds and flowers for virtuous souls.",
                "sub_areas": [],
                "npcs": ["Heavenly Guide", "Cloud Baker"],
            },
            "Hell": {
                "kind": "afterlife",
                "can_train": True,
                "has_bed": False,
                "base_desc": "Fiery realm of trials and ruthless fiends for wicked souls.",
                "sub_areas": ["Hell Gauntlet Training Grounds"],
                "npcs": ["Go lowest-tier Fiend", "Hell Warden", "Oni Brute"],
            },
        },
    },
}

ALL_FURNITURE_KEYS = [k for k, v in ITEMS_DB.items() if v.get("category") == "furniture"]
for _fkey in ALL_FURNITURE_KEYS:
    _fitem = ITEMS_DB[_fkey]
    _fitem.setdefault("desc", f"A carefully crafted {_fitem['name'].lower()}, designed to bring comfort, character, and a lived-in sense of place to your home.")
    _fitem["desc"] = _fitem["desc"].rstrip() + " Its finish, proportions, and materials are chosen to give a home a lived-in sense of warmth and character."
WEIGHTED_GEAR_KEYS = [
    "weighted_wristbands_20",
    "weighted_boots_40",
    "turtle_shell_20",
    "turtle_shell_40",
    "weighted_shirt_100",
    "piccolo_cape_turban",
    "weighted_gi",
    "king_kai_gi_1000",
    "heavy_weights",
    "grand_kai_weights_10000",
]

# Additional wilderness destinations provide more varied spawn pools and Dragon Ball scattering locations.
PLANETS["Earth"]["areas"].update({
    "Northern Tundra": {"kind":"wilderness","can_train":True,"has_bed":False,"is_monster":True,"base_desc":"A vast frozen frontier of wind-carved ridges, buried ruins, and hardy predators.","sub_areas":["Glacier Ravine","Abandoned Polar Research Camp"],"npcs":["Ice Wolf Pack","Frost Bear","Tundra Raptor","Polar Brute","Cave Stalker"]},
    "Southern Badlands": {"kind":"wilderness","can_train":True,"has_bed":False,"is_monster":True,"base_desc":"A sun-scorched expanse of mesas, dry riverbeds, and dangerous prehistoric wildlife.","sub_areas":["Sunken Mesa","Dry River Training Basin"],"npcs":["Desert Stalker","Horned Behemoth","Sand Raptor","Dustfang Pack"]},
    "Eastern Forest": {"kind":"wilderness","can_train":True,"has_bed":False,"is_monster":True,"base_desc":"An immense old-growth forest with hidden clearings and territorial beasts.","sub_areas":["Moss-Covered Shrine","Deepwood Clearing"],"npcs":["Forest Wolf","Giant Forest Ape","Thornback Boar","Canopy Serpent"]},
})

PLANETS["Earth"]["areas"].update({
    "Ginger Town": {"kind":"city","can_train":False,"has_bed":False,"base_desc":"A quiet industrial city whose streets became infamous during the emergence of the bio-android Cell.","sub_areas":["Ginger Town Commercial District","Ginger Town Residential Quarter"],"npcs":["Ginger Town Citizen","Ginger Town Merchant"]},
    "Northern Mountains (Dr. Gero's Lab)": {"kind":"wilderness","can_train":True,"has_bed":False,"base_desc":"A remote mountain range concealing the abandoned Red Ribbon research complex where Dr. Gero created his androids.","sub_areas":["Dr. Gero's Laboratory","Underground Android Hangar"],"npcs":["Abandoned Security Drone","Red Ribbon Research Robot"]},
})

PLANETS["Namek"]["areas"].update({
    "Western Ajissa Expanse": {"kind":"wilderness","can_train":True,"has_bed":False,"is_monster":True,"base_desc":"Open turquoise plains and scattered stone forests stretching beyond the settled villages.","sub_areas":["Western Spire Field","Ancient Namekian Ruins"],"npcs":["Namekian Marsh Beast","Ajissa Stalker","Frieza Scout Patrol","Sporeback Lizard"]},
    "Southern Badlands": {"kind":"wilderness","can_train":True,"has_bed":False,"is_monster":True,"base_desc":"A barren southern plateau of cracked earth, mineral pools, and isolated stone pillars.","sub_areas":["Sulfur Flats","South Ridge"],"npcs":["Namekian Cave Beast","Frieza Raider Patrol","Crystal Shellback"]},
})
PLANETS["Vegeta"]["areas"].update({
    "Royal Hunting Grounds": {"kind":"wilderness","can_train":True,"has_bed":False,"is_monster":True,"base_desc":"A brutal high-gravity hunting range reserved for Saiyan warriors proving their strength.","sub_areas":["Predator Basin","Blackstone Training Crater"],"npcs":["Vegeta Apex Raptor","Saiyan War Beast","Blackstone Crusher","Royal Hunting Stalker"]},
    "Ashen Wastes": {"kind":"wilderness","can_train":True,"has_bed":False,"is_monster":True,"base_desc":"A desolate volcanic plain littered with ancient impact craters and dangerous wildlife.","sub_areas":["Ashfall Ridge","Magma Scar"],"npcs":["Ashen Ravager","Magma Hornbeast","Saiyan Wasteland Raider"]},
})



NPCS_DB = {
    "Bulma": {
        "role": "vendor",
        "sub_area": "Capsule Corp HQ",
        "hostile": False,
        "pl": 50,
        "desc": "Genius Capsule Corp scientist & inventor of the Capsule Dragon Radar.",
        "items": ["dragon_radar", "scouter_t1", "scouter_t2", "scouter_t3", "capsule_soda", "gravitron_t1", "gravitron_t2", "gravitron_t3", "potara_pair"],
        "greeting": "Welcome to Capsule Corp HQ! Need a Dragon Radar, Scouter, or Gravitron?",
    },
    "West City Starship Dealer": {"role": "ship_vendor", "hostile": False, "pl": 120, "desc": "West City spaceport dealer selling Attack Pods, Cruisers, and Starships.", "greeting": "Looking for a ride off-world? Browse available starships right here."},
    "Central City Starship Dealer": {"role": "ship_vendor", "hostile": False, "pl": 150, "desc": "Central City aerospace dealer offering long-range vessels.", "greeting": "Every starship tested for deep-space travel."},
    "East City Starship Dealer": {"role": "ship_vendor", "hostile": False, "pl": 130, "desc": "East City dockyard shipwright selling starships.", "greeting": "Need a ship to reach Namek or other planets?"},
    "South City Starship Dealer": {"role": "ship_vendor", "hostile": False, "pl": 130, "desc": "South City orbital ship dealer.", "greeting": "Reliable ships ready for launch."},
    "Namekian Starship Dealer": {"role": "ship_vendor", "hostile": False, "pl": 2200, "desc": "Namekian star-craft specialist.", "greeting": "Our vessels glide smoothly across the cosmos."},
    "Saiyan Starship Dealer": {"role": "ship_vendor", "hostile": False, "pl": 4500, "desc": "Saiyan pod & cruiser quartermaster.", "greeting": "Reinforced pods and ships built for warriors."},
    "Yardrat Starship Dealer": {"role": "ship_vendor", "hostile": False, "pl": 4000, "desc": "Yardrat astral vessel supplier.", "greeting": "Calm vessels for traversing star lanes."},
    "Kanassa Starship Dealer": {"role": "ship_vendor", "hostile": False, "pl": 3800, "desc": "Kanassa space-dock merchant.", "greeting": "Sturdy hulls for cosmic storms."},
    "Arlia Starship Dealer": {"role": "ship_vendor", "hostile": False, "pl": 3500, "desc": "Arlia hangar ship dealer.", "greeting": "Fast thrusters for getting out of Arlia."},
    "Conut Starship Dealer": {"role": "ship_vendor", "hostile": False, "pl": 3000, "desc": "Conut starport shipwright.", "greeting": "Peaceful craft for exploring new worlds."},
    "Vampa Starship Dealer": {"role": "ship_vendor", "hostile": False, "pl": 12000, "desc": "Vampa frontier salvage & ship dealer.", "greeting": "Don't get stranded on Vampa—pick up a ship."},
    "West City Furniture Vendor": {"role": "vendor", "hostile": False, "pl": 120, "desc": "West City furniture specialist stocking beds, tables, sofas, and decor.", "items": ALL_FURNITURE_KEYS[:22], "greeting": "Browse West City's finest furniture!"},
    "Central City Furniture Vendor": {"role": "vendor", "hostile": False, "pl": 140, "desc": "Central City furniture dealer with luxury and training furnishings.", "items": ALL_FURNITURE_KEYS[12:38], "greeting": "Welcome to Central City Furniture! Furnish your apartment, house, or mansion."},
    "East City Furniture Vendor": {"role": "vendor", "hostile": False, "pl": 120, "desc": "East City furniture merchant.", "items": ALL_FURNITURE_KEYS[8:34], "greeting": "Quality furniture built to last."},
    "South Furniture Maker": {"role": "vendor", "hostile": False, "pl": 140, "desc": "Handcrafted furniture artisan of South City.", "items": ALL_FURNITURE_KEYS[20:], "greeting": "Handcrafted furniture for South City homes!"},
    "Namekian Furniture Vendor": {"role": "vendor", "hostile": False, "pl": 1800, "desc": "Namekian furniture craftsman.", "items": ["bed_item", "futon_bed", "sofa_item", "ajissa_tea_table", "ajissa_bonsai", "namek_stool", "training_dummy", "hot_tub_item"], "greeting": "Peaceful furnishings crafted on Namek."},
    "Saiyan Furniture Vendor": {"role": "vendor", "hostile": False, "pl": 3500, "desc": "Heavy-duty Saiyan furnishings built for 10x gravity.", "items": ["saiyan_bunk", "dining_table", "banquet_table", "training_dummy", "workout_bench", "saiyan_banner", "arm_wrestling_table"], "greeting": "Sturdy Saiyan furniture that won't buckle under heavy gravity!"},
    "Yardrat Furniture Vendor": {"role": "vendor", "hostile": False, "pl": 4000, "desc": "Meditation and spirit-sanctum furniture from Yardrat.", "items": ["futon_bed", "cloud_hammock", "tatami_mat_set", "tea_kettle_set", "zen_rock_garden", "holo_map_table"], "greeting": "Calm furnishings for spirit focus."},
    "Kanassa Furniture Vendor": {"role": "vendor", "hostile": False, "pl": 3500, "desc": "Storm-tested Kanassa furnishings.", "items": ["bed_item", "sofa_item", "star_globe", "bookshelf_item", "cooking_hearth"], "greeting": "Anchored furnishings for breezy cliffs."},
    "Arlia Furniture Vendor": {"role": "vendor", "hostile": False, "pl": 3000, "desc": "Arena and stronghold furniture from Arlia.", "items": ["iron_anvil", "weapon_rack", "punch_machine", "frieza_throne", "trophy_case"], "greeting": "Tough furnishings for tough fighters."},
    "Conut Furniture Vendor": {"role": "vendor", "hostile": False, "pl": 2500, "desc": "Natural wood furniture from Planet Conut.", "items": ["futon_bed", "dining_table", "ajissa_bonsai", "cloud_rug", "tea_kettle_set"], "greeting": "Warm woodland pieces from Conut."},
    "Vampa Furniture Vendor": {"role": "vendor", "hostile": False, "pl": 12000, "desc": "Rugged frontier furnishings from Vampa.", "items": ["saiyan_bunk", "cooking_hearth", "med_cabinet", "strategy_board", "iron_anvil"], "greeting": "Survival-grade furnishings for Vampa."},
    "West City Diner Chef": {"role": "vendor", "hostile": False, "pl": 110, "desc": "Serves hearty meals, drinks, and buys monster meat.", "items": FOOD_AND_DRINK_KEYS + ["senzu_bean", "saibaman_seed"], "greeting": "Fresh meals and cold drinks to keep your Hunger and Thirst up!"},
    "Central Bistro Host": {"role": "vendor", "hostile": False, "pl": 120, "desc": "Central City bistro serving dishes and drinks.", "items": FOOD_AND_DRINK_KEYS, "greeting": "Eat well before a big fight!"},
    "East City Food Stand": {"role": "vendor", "hostile": False, "pl": 110, "desc": "East City dockside food and drink vendor.", "items": FOOD_AND_DRINK_KEYS, "greeting": "Hot food and cold drinks right by the harbor!"},
    "South City Noodle House": {"role": "vendor", "hostile": False, "pl": 110, "desc": "South City noodle shop and refreshment stand.", "items": FOOD_AND_DRINK_KEYS, "greeting": "Noodles, stews, and refreshing drinks served hot!"},
    "Beachside Vendor": {"role": "vendor", "hostile": False, "pl": 100, "desc": "Coastal drink and snack stand.", "items": ["capsule_soda", "fruit_nectar", "ramen_bowl", "senbei_rice_cake"], "greeting": "Cold drinks and snacks!"},
    "Guru Village Food & Tea Stall": {"role": "vendor", "hostile": False, "pl": 1800, "desc": "Namekian food and spring water vendor in Guru's Village.", "items": FOOD_AND_DRINK_KEYS, "greeting": "Pure spring water and hearty Namekian dishes."},
    "Namekian Artisan": {"role": "vendor", "hostile": False, "pl": 2000, "desc": "Namekian supply & refreshment artisan.", "items": ["namek_water", "ajissa_herb_stew", "korin_tea", "senzu_bean"], "greeting": "Pure spring water and healing beans."},
    "Namekian Tea Keeper": {"role": "vendor", "hostile": False, "pl": 1500, "desc": "Namekian tea and meal keeper.", "items": ["namek_water", "korin_tea", "ajissa_herb_stew", "dino_steak"], "greeting": "Warm herbal infusion for tired travelers."},
    "Saiyan Ration Vendor": {"role": "vendor", "hostile": False, "pl": 2500, "desc": "High-calorie rations and drinks for 10x gravity training.", "items": FOOD_AND_DRINK_KEYS + ["senzu_bean"], "greeting": "Eat massive portions to survive 10x gravity!"},
    "Yardrat Spirit Kitchen": {"role": "vendor", "hostile": False, "pl": 4000, "desc": "Yardrat kitchen serving spirit teas and light meals.", "items": FOOD_AND_DRINK_KEYS, "greeting": "Balanced spirit nourishment."},
    "Yardrat Supply Elder": {"role": "vendor", "hostile": False, "pl": 5000, "desc": "Yardrat supply keeper.", "items": ["namek_water", "spirit_infusion", "korin_tea", "senzu_bean"], "greeting": "Peace and clarity of mind."},
    "Kanassa Coastal Kitchen": {"role": "vendor", "hostile": False, "pl": 3500, "desc": "Kanassa town food and drink vendor.", "items": FOOD_AND_DRINK_KEYS, "greeting": "Warm coastal fare for travelers."},
    "Kanassa Trader": {"role": "vendor", "hostile": False, "pl": 4000, "desc": "Kanassa provisioner.", "items": ["dino_steak", "gyoza_platter", "namek_water", "senzu_bean"], "greeting": "Storm-tested goods."},
    "Arlia Pit Mess Hall": {"role": "vendor", "hostile": False, "pl": 3000, "desc": "Arlia arena food and drink vendor.", "items": FOOD_AND_DRINK_KEYS, "greeting": "Fuel up before stepping into the pits."},
    "Arena Provisioner": {"role": "vendor", "hostile": False, "pl": 3000, "desc": "Arena supply merchant.", "items": ["senzu_bean", "dino_steak", "capsule_soda", "electrolyte_brew"], "greeting": "Supplies for pit fighters."},
    "Conut Valley Cafe": {"role": "vendor", "hostile": False, "pl": 2500, "desc": "Conut town cafe and drink stand.", "items": FOOD_AND_DRINK_KEYS, "greeting": "Fresh valley treats and drinks."},
    "Conut Carpenters": {"role": "vendor", "hostile": False, "pl": 2500, "desc": "Conut crafters & provisioners.", "items": ["senzu_bean", "dino_steak", "fruit_nectar"], "greeting": "Fine craft and provisions from Conut."},
    "Vampa Outpost Mess": {"role": "vendor", "hostile": False, "pl": 12000, "desc": "Vampa outpost food and drink vendor.", "items": FOOD_AND_DRINK_KEYS + ["senzu_bean"], "greeting": "Hot rations in the monster wastes."},
    "Frontier Quartermaster": {"role": "vendor", "hostile": False, "pl": 15000, "desc": "Frontier survival gear & rations.", "items": ["senzu_bean", "dino_steak", "saiyan_feast_roast", "heavy_weights", "grand_kai_weights_10000"], "greeting": "Survival gear for Vampa."},
    "Master Roshi": {"role": "trainer", "hostile": False, "pl": 350, "teaches": ["Power Up", "Sense", "Kamehameha", "Solar Flare (Taiyoken)", "Destructo Disc (Kienzan)", "Scatter Kamehameha", "Afterimage Strike"], "greeting": "Train hard! Check the skill list to see requirements for each technique."},
    "Turtle": {"role": "info", "hostile": False, "pl": 20, "desc": "Master Roshi's faithful 1,000-year-old tortoise companion.", "greeting": "I'm Turtle! Master Roshi is right here on the island."},
    "Island Crab": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 45, "reward_zeni": 140, "xp": 60, "greeting": "*Snaps claws on the sandy shore!*"},
    "Grassland Wolf": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 65, "reward_zeni": 180, "xp": 80, "greeting": "*Howls across the tall grass!*"},
    "Field Boar": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 85, "reward_zeni": 220, "xp": 95, "greeting": "*Charges through the meadow!*"},
    "Meadow Fox": {"role": "enemy", "is_monster": True, "hostile": False, "pl": 40, "reward_zeni": 110, "xp": 50, "greeting": "*Twitches ears in the breeze*"},
    "Roaming Bandit": {"role": "enemy", "is_monster": False, "hostile": True, "pl": 110, "reward_zeni": 320, "xp": 120, "greeting": "Your Zeni or your life!"},
    "Mountain Wyvern": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 320, "reward_zeni": 650, "xp": 240, "greeting": "*Dives from the rocky peaks!*"},
    "Stone Golem": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 440, "reward_zeni": 850, "xp": 300, "greeting": "*Boulders grind as it rises!*"},
    "Crag Basilisk": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 580, "reward_zeni": 1100, "xp": 380, "greeting": "*Hisses atop the canyon ridge!*"},
    "Cliff Hawk": {"role": "enemy", "is_monster": True, "hostile": False, "pl": 170, "reward_zeni": 340, "xp": 140, "greeting": "*Screeches high above the crags*"},
    "Capsule Street Thug": {"role": "enemy", "is_monster": False, "hostile": True, "pl": 75, "reward_zeni": 200, "xp": 75, "greeting": "Hand over your Zeni, weakling!"},
    "West City Citizen": {"role": "info", "hostile": False, "pl": 40, "desc": "Everyday resident of West City.", "greeting": "Have you checked out Capsule Corp HQ or the Apartment Complex?"},
    "World Tournament Announcer": {"role": "info", "hostile": False, "pl": 150, "desc": "Energetic host of the Budokai Tenkaichi.", "greeting": "Check the World Events tab for the 4-hour Budokai Tenkaichi countdown!"},
    "Street Brawler": {"role": "enemy", "is_monster": False, "hostile": True, "pl": 125, "reward_zeni": 320, "xp": 115, "greeting": "Let's test your stance!"},
    "Central Shopper": {"role": "info", "hostile": False, "pl": 50, "desc": "Visitor browsing Central City.", "greeting": "Central City has big neighborhoods and shops!"},
    "East City Merchant": {"role": "vendor", "hostile": False, "pl": 130, "desc": "East City gear & training weights merchant.", "items": WEIGHTED_GEAR_KEYS + ["saibaman_seed", "senzu_bean"], "greeting": "Turtle Shells, Wristbands, Weighted Gis, and Saiyan Weights right here!"},
    "Harbor Dockworker": {"role": "info", "hostile": False, "pl": 110, "greeting": "Ships can fly to mortal planets once you own one."},
    "Port Sailor": {"role": "info", "hostile": False, "pl": 85, "desc": "Sailor along the East City coast.", "greeting": "The sea breeze out here is refreshing."},
    "Red Ribbon Scout": {"role": "enemy", "is_monster": False, "hostile": True, "pl": 240, "reward_zeni": 550, "xp": 190, "greeting": "The Red Ribbon Army rises again!"},
    "Dojo Sensei": {"role": "trainer", "hostile": False, "pl": 650, "teaches": ["Power Up", "Sense", "Suppress", "Kamehameha", "Wolf Fang Fist", "Dodon Ray", "Spirit Ball (Sokidan)"], "greeting": "Train hard and master your fundamentals!"},
    "Dojo Student": {"role": "info", "hostile": False, "pl": 140, "desc": "Martial arts student practicing in South City.", "greeting": "Every strike takes discipline and mastery."},
    "Pack Raptor": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 115, "reward_zeni": 250, "xp": 95, "greeting": "*Screech!*"},
    "Wild Sabertooth": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 195, "reward_zeni": 410, "xp": 150, "greeting": "*Growls low in the canyon*"},
    "Red Tyrannosaurus": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 290, "reward_zeni": 580, "xp": 210, "greeting": "*ROOOAAAR!*"},
    "Badlands Alpha Beast": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 520, "reward_zeni": 950, "xp": 350, "greeting": "*A towering alpha beast asserts its territory!*"},
    "Hermit Survivalist": {"role": "vendor", "hostile": False, "pl": 350, "desc": "Wilderness supply trader.", "items": ["senzu_bean", "turtle_shell_40", "weighted_wristbands_20", "piccolo_cape_turban", "weighted_gi", "dino_steak", "namek_water"], "greeting": "Wilderness is rough—stay fed and grab weighted gear!"},
    "Korin": {"role": "trainer", "hostile": False, "pl": 2200, "gives_nimbus": True, "teaches": ["Power Up", "Sense", "Suppress", "Solar Flare (Taiyoken)"], "greeting": "You made it up! I can teach Power Up, Sense, Suppress, and Solar Flare."},
    "Yajirobe": {"role": "info", "hostile": False, "pl": 900, "desc": "A wary swordsman who often visits Korin's Tower. He keeps an eye on Korin's Senzu Bean crop.", "greeting": "Huh? You want beans? Korin grows them. Don't go eating the whole crop at once."},
    "Tower Guardian Cat": {"role": "info", "hostile": False, "pl": 280, "greeting": "Korin's staff leads up to Kami's Lookout."},
    "Kami": {"role": "trainer", "hostile": False, "pl": 4500, "teaches": ["Power Up", "Sense", "Suppress", "Masenko", "Tri-Beam (Kikoho)", "Neo Tri-Beam (Shin Kikoho)", "Multi-Form Technique", "Special Beam Cannon (Makankosappo)", "Hellzone Grenade", "Light Grenade", "Burning Attack", "Finish Buster", "Shining Sword Attack", "Heat Dome Attack", "Galactic Donut", "Super Ghost Kamikaze Attack"], "greeting": "The Hyperbolic Time Chamber opens during the Cell Saga."},
    "Mr. Popo": {"role": "vendor", "hostile": False, "pl": 2800, "desc": "Lookout supply & training gear keeper.", "items": ["senzu_bean", "weighted_shirt_100", "piccolo_cape_turban", "weighted_gi", "king_kai_gi_1000", "heavy_weights", "korin_tea", "cloud_berry_tart"], "greeting": "First rule of Popo's training: respect the Lookout."},
    "Time Chamber Echo": {"role": "enemy", "is_monster": False, "hostile": True, "pl": 12000, "reward_zeni": 4500, "xp": 2000, "greeting": "...Your own shadow challenges you..."},
    "Grand Elder Guru": {"role": "trainer", "hostile": False, "pl": 11000, "unlock_potential": True, "teaches": ["Power Up", "Sense"], "greeting": "Let me unlock the dormant potential within you."},
    "Nail": {"role": "enemy", "is_monster": False, "hostile": False, "pl": 32000, "reward_zeni": 8000, "xp": 4200, "greeting": "I protect Grand Elder Guru with my life!"},
    "Frieza Scout (PL 1,500)": {"role": "enemy", "is_monster": False, "hostile": True, "pl": 1100, "reward_zeni": 1500, "xp": 800, "greeting": "Lord Frieza's scouts spot you immediately!"},
    "Frieza Trooper (PL 4,200)": {"role": "enemy", "is_monster": False, "hostile": True, "pl": 2800, "reward_zeni": 2800, "xp": 1500, "greeting": "You dare resist the Frieza Force?!"},
    "Frieza Recon Squad (PL 6,500)": {"role": "enemy", "is_monster": False, "hostile": True, "pl": 4200, "reward_zeni": 4200, "xp": 2300, "greeting": "Recon squad—open fire on sight!"},
    "Frieza Elite Commando (PL 9,800)": {"role": "enemy", "is_monster": False, "hostile": True, "pl": 6800, "reward_zeni": 6800, "xp": 3600, "greeting": "Elite Frieza Force on duty—you won't survive!"},
    "Frieza Assault Squad (PL 10,000)": {"role": "enemy", "is_monster": False, "hostile": True, "pl": 7500, "reward_zeni": 7500, "xp": 4000, "greeting": "Assault squad engaging on sight!"},
    "Elder Moori": {"role": "info", "hostile": False, "pl": 2800, "greeting": "Protect the Namekian Dragon Balls with wisdom."},
    "Namekian Woodcrafter": {"role": "vendor", "hostile": False, "pl": 1500, "desc": "Namekian wood furniture crafter.", "items": ["ajissa_tea_table", "ajissa_bonsai", "namek_stool"], "greeting": "Carved from Namekian ajissa wood."},
    "Giant Namekian Crab": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 1600, "reward_zeni": 1800, "xp": 1000, "greeting": "*Clack-clack!*"},
    "Namekian Swamp Beast": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 2400, "reward_zeni": 2400, "xp": 1350, "greeting": "*Sloshes through the marsh!*"},
    "Spore Wyvern": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 3800, "reward_zeni": 3500, "xp": 1900, "greeting": "*Shrieks from the mist!*"},
    "King Vegeta (Echo)": {"role": "trainer", "hostile": False, "pl": 14000, "teaches": ["Power Up", "Sense", "Suppress", "Galick Gun", "Big Bang Attack", "Dirty Fireworks", "Lucora Gun"], "greeting": "10x gravity separates true elites from the weak."},
    "Saiyan Armory Smith": {"role": "vendor", "hostile": False, "pl": 4000, "desc": "Saiyan scouters & heavy weights.", "items": ["scouter_t2", "scouter_t3", "weighted_gi", "king_kai_gi_1000", "heavy_weights", "saibaman_seed"], "greeting": "Saiyan battle tech and heavy weights."},
    "Arrogant Saiyan Brute": {"role": "enemy", "is_monster": False, "hostile": True, "pl": 5500, "reward_zeni": 5000, "xp": 2800, "greeting": "Trash like you shouldn't breathe Saiyan air!"},
    "Wild Saibaman": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 1200, "reward_zeni": 1400, "xp": 800, "greeting": "*Hisses and lunges!*"},
    "Pack Wolf-Drake": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 4200, "reward_zeni": 4000, "xp": 2200, "greeting": "*Howls!*"},
    "Crimson Horned Beast": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 6800, "reward_zeni": 6200, "xp": 3400, "greeting": "*Charges through 10x gravity!*"},
    "Pybara": {"role": "trainer", "hostile": False, "pl": 45000, "teaches": ["Power Up", "Sense", "Suppress", "Instant Transmission Strike", "Warp Kamehameha"], "greeting": "Control of spirit is greater than raw power alone."},
    "Spirit Sparring Adept": {"role": "enemy", "is_monster": False, "hostile": True, "pl": 26000, "reward_zeni": 11000, "xp": 6500, "greeting": "Let us test your spirit control!"},
    "Mist Strider": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 16000, "reward_zeni": 7500, "xp": 4500, "greeting": "*Emerges silently*"},
    "Luminous Stalker": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 22000, "reward_zeni": 9500, "xp": 5500, "greeting": "*Glows faintly in the dark*"},
    "Kanassa Seer": {"role": "info", "hostile": False, "pl": 12000, "greeting": "Visions of great battles echo across the stars."},
    "Storm Raider": {"role": "enemy", "is_monster": False, "hostile": True, "pl": 9500, "reward_zeni": 6500, "xp": 3800, "greeting": "This cliffside is ours!"},
    "Gale Raptor": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 7800, "reward_zeni": 5200, "xp": 3100, "greeting": "*Swoops from the gale!*"},
    "Thunder Horn": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 12500, "reward_zeni": 8200, "xp": 4700, "greeting": "*Crackles with static*"},
    "Arlian Warden": {"role": "info", "hostile": False, "pl": 8500, "greeting": "Only the strong survive Arlia's pits."},
    "Pit Enforcer": {"role": "enemy", "is_monster": False, "hostile": True, "pl": 8200, "reward_zeni": 6000, "xp": 3500, "greeting": "Step into the arena!"},
    "Cinder Beast": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 7200, "reward_zeni": 5000, "xp": 3000, "greeting": "*Roars with embers*"},
    "Magma Crawler": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 10500, "reward_zeni": 7200, "xp": 4200, "greeting": "*Scorches the ash*"},
    "Conut Elder": {"role": "info", "hostile": False, "pl": 7500, "greeting": "Keep your heart pure even in dark times."},
    "Forest Rogue": {"role": "enemy", "is_monster": False, "hostile": True, "pl": 6200, "reward_zeni": 4800, "xp": 2800, "greeting": "Empty your pockets!"},
    "Shadow Panther": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 8800, "reward_zeni": 6200, "xp": 3600, "greeting": "*Pounces from the shadows*"},
    "Elder Treant Beast": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 11500, "reward_zeni": 7800, "xp": 4500, "greeting": "*Ancient roots groan*"},
    "Vampa Scavenger": {"role": "info", "hostile": False, "pl": 18000, "greeting": "Watch out for the beasts out there—even apex predators."},
    "Razorback Fiend": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 48000, "reward_zeni": 16000, "xp": 9500, "greeting": "*Charges relentlessly!*"},
    "Vampa Leviathan Fang": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 90000, "reward_zeni": 28000, "xp": 16500, "greeting": "*Colossal jaws snap!*"},
    "Apex Stalker": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 140000, "reward_zeni": 42000, "xp": 25000, "greeting": "*Eyes lock onto your ki!*"},
    "Supreme Kai": {"role": "trainer", "hostile": False, "pl": 2500000, "teaches": ["Power Up", "Sense", "Suppress", "Final Flash", "Final Explosion (Atonement)", "Father-Son Kamehameha", "Dragon Fist", "Supernova", "Death Beam", "Death Ball", "Death Saucer", "Eraser Cannon", "Gigantic Meteor", "Soul Punisher (Stardust Breaker)", "Big Bang Kamehameha", "Final Kamehameha", "Spirit Sword", "Chocolate Beam (Transfiguration)", "Vanishing Ball", "Human Extinction Attack"], "greeting": "You have reached the realm of the Kais."},
    "Kibito": {"role": "info", "hostile": False, "pl": 900000, "greeting": "Respect the sacred grounds of the Supreme Kais."},
    "Golden Stag": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 450000, "reward_zeni": 22000, "xp": 14000, "greeting": "*Radiates golden aura*"},
    "Celestial Guardian Construct": {"role": "enemy", "is_monster": True, "hostile": True, "pl": 1200000, "reward_zeni": 50000, "xp": 32000, "greeting": "*Ancient stone mechanism awakens*"},
    "King Yemma": {"role": "judge", "hostile": False, "pl": 500000, "greeting": "I am King Yemma! I judge souls and can resurrect you to your death spot when your time is ready."},
    "Afterlife Clerk": {"role": "info", "hostile": False, "pl": 2000, "greeting": "All souls pass through Check-In Station."},
    "Snake Princess (Illusion)": {"role": "info", "hostile": False, "pl": 4500, "greeting": "Stay on Snake Way if you want to reach King Kai!"},
    "Lost Soul": {"role": "enemy", "is_monster": False, "hostile": True, "pl": 2200, "reward_zeni": 1100, "xp": 650, "greeting": "*Wails in wandering madness*"},
    "King Kai": {"role": "trainer", "hostile": False, "pl": 28000, "teaches": ["Kaioken", "Power Up", "Sense", "Suppress", "Spirit Bomb (Genki Dama)", "Super Kamehameha", "Super Spirit Bomb", "Kaioken Rush"], "greeting": "PL 500+? Train under 10x gravity and check master skill requirements!"},
    "Bubbles": {"role": "info", "hostile": False, "pl": 800, "greeting": "*Chitters playfully in 10x gravity*"},
    "Gregory": {"role": "info", "hostile": False, "pl": 800, "greeting": "*Chirps with a hammer*"},
    "Heavenly Guide": {"role": "info", "hostile": False, "pl": 20000, "greeting": "Peace be upon you in Heaven."},
    "Cloud Baker": {"role": "vendor", "hostile": False, "pl": 10000, "desc": "Cloud treats & drinks in Heaven.", "items": ["cloud_berry_tart", "namek_water", "korin_tea", "senzu_bean"], "greeting": "Cloud-spun treats for virtuous souls."},
    "Go lowest-tier Fiend": {"role": "enemy", "is_monster": False, "hostile": True, "pl": 9500, "reward_zeni": 3600, "xp": 2200, "greeting": "Welcome to Hell's torment!"},
    "Hell Warden": {"role": "enemy", "is_monster": False, "hostile": True, "pl": 42000, "reward_zeni": 14000, "xp": 8800, "greeting": "None escape Hell easily!"},
    "Oni Brute": {"role": "enemy", "is_monster": False, "hostile": True, "pl": 80000, "reward_zeni": 25000, "xp": 15000, "greeting": "*Swings iron club!*"},
}

STORY_SAGAS = [
    {"id":"raditz","required_age":761,"name":"Raditz Saga","req_planet":"Earth","req_area":"Grasslands","reward_zeni":5000,"reward_xp":950,"desc":"Confront Raditz in the Grasslands.","stages":[{"name":"Raditz","pl":1100,"intro":"Raditz lands in the Grasslands with his scouter locked onto you!"}]},
    {"id":"saiyan","required_age":762,"name":"Saiyan Saga","req_planet":"Earth","req_area":"Rocky Mountains","reward_zeni":22000,"reward_xp":3200,"desc":"Saibamen, Nappa, Vegeta, and Oozaru Vegeta.","stages":[
        {"name":"Saibamen","pl":850,"enemies":[{"name":f"Saibaman {i}","pl":850} for i in range(1,6)],"intro":"Five Saibamen burst from the soil and surround the fighters!"},
        {"name":"Nappa","pl":2600,"intro":"Nappa crushes the ground and steps forward!"},
        {"name":"Vegeta","pl":11500,"intro":"Prince Vegeta descends into the rocky battlefield!"},
        {"name":"Oozaru Vegeta","pl":92000,"intro":"Vegeta's body swells as he becomes a Great Ape!"}]},
    {"id":"namek","required_age":762,"name":"Namek Saga","req_planet":"Namek","req_area":"Guru's Village","reward_zeni":45000,"reward_xp":9000,"desc":"Frieza's soldiers, Cui, Dodoria, and Zarbon.","stages":[
        {"name":"Frieza Soldiers","pl":7000,"enemies":[{"name":"Frieza Soldier 1","pl":7000},{"name":"Frieza Soldier 2","pl":7000}],"intro":"Two Frieza Force soldiers move to intercept you!"},
        {"name":"Cui","pl":18000,"intro":"Cui arrives, furious to find Vegeta's trail!"},
        {"name":"Dodoria","pl":22000,"intro":"Dodoria blocks the path to the village!"},
        {"name":"Zarbon","pl":24000,"intro":"Zarbon calmly removes his scouter and attacks!","phases":[{"name":"Zarbon","pl":24000},{"name":"Monster Zarbon","pl":32000,"heal_fraction":0.20}]}]},
    {"id":"ginyu","required_age":762,"name":"Ginyu Force Saga","req_planet":"Namek","req_area":"Guru's Village","reward_zeni":65000,"reward_xp":13000,"desc":"Guldo, Recoome, Jeice and Burter, then Captain Ginyu.","stages":[
        {"name":"Guldo","pl":10000,"intro":"Guldo steps forward, preparing to stop time!"},
        {"name":"Recoome","pl":45000,"intro":"Recoome lands with a theatrical pose!"},
        {"name":"Jeice & Burter","pl":50000,"enemies":[{"name":"Jeice","pl":45000},{"name":"Burter","pl":50000}],"intro":"Jeice and Burter attack together!"},
        {"name":"Captain Ginyu","pl":120000,"intro":"Captain Ginyu takes the field!"}]},
    {"id":"frieza","required_age":762,"name":"Frieza Saga","req_planet":"Namek","req_area":"Guru's Village","reward_zeni":120000,"reward_xp":22000,"desc":"Defeat Frieza through all five forms.","stages":[
        {"name":"Frieza","pl":530000,"intro":"Frieza reveals his first form. The tyrant's power is only beginning to surface!","phases":[{"name":"Frieza (First Form)","pl":530000},{"name":"Frieza (Second Form)","pl":1000000},{"name":"Frieza (Third Form)","pl":2000000},{"name":"Frieza (Final Form)","pl":60000000},{"name":"Frieza (Final Form — 100%)","pl":120000000}]}]},
    {"id":"android","required_age":767,"name":"Android Saga","req_planet":"Earth","req_area":"Central City","reward_zeni":350000,"reward_xp":65000,"desc":"The Androids arrive and the hunt for Cell begins.","stages":[
        {"name":"Android 19 & 20","pl":120000000,"enemies":[{"name":"Android 19","pl":100000000},{"name":"Android 20","pl":115000000,"escape_at_fraction":0.75}],"intro":"Androids 19 and 20 attack in Central City!"},
        {"name":"Androids 16, 17 & 18","pl":180000000,"req_area":"Dr. Gero's Laboratory","lethal":False,"enemies":[{"name":"Android 16","pl":210000000},{"name":"Android 17","pl":165000000,"kill_target_on_first_turn":"Android 20"},{"name":"Android 18","pl":155000000},{"name":"Android 20","pl":115000000}],"intro":"The laboratory doors open. Androids 16, 17, and 18 emerge. Android 17 turns on Dr. Gero!"},
        {"name":"Imperfect Cell — First Appearance","pl":250000000,"req_area":"Ginger Town","intro":"A terrible presence stalks the streets of Ginger Town. Imperfect Cell reveals himself!"}]},
    {"id":"cell","required_age":767,"name":"Cell Saga","req_planet":"Earth","req_area":"Ginger Town","reward_zeni":850000,"reward_xp":180000,"desc":"Follow Cell's evolution through his perfect form and the Cell Games.","stages":[
        {"name":"Android 17 & Imperfect Cell","pl":380000000,"script":"cell_android17_absorption","enemies":[{"name":"Android 17","pl":165000000,"script_role":"android17"},{"name":"Imperfect Cell","pl":380000000,"script_role":"imperfect_cell"}],"intro":"Cell returns for Android 17. The battle for absorption begins!"},
        {"name":"Semi-Perfect Cell","pl":500000000,"script":"cell_android18_absorption","enemies":[{"name":"Semi-Perfect Cell","pl":500000000,"script_role":"semi_perfect_cell"}],"intro":"Cell has absorbed Android 17 and become Semi-Perfect! Android 18 is in danger."},
        {"name":"Perfect Cell — Cell Games Challenge","pl":700000000,"script":"cell_games_exhibition","enemies":[{"name":"Perfect Cell","pl":700000000,"script_role":"perfect_cell_exhibition"}],"intro":"Cell absorbs Android 18 and reaches perfection. He toys with you, then announces the Cell Games!"},
        {"name":"Perfect Cell — Cell Games","pl":950000000,"intro":"The Cell Games begin. Perfect Cell awaits!","phases":[{"name":"Perfect Cell","pl":950000000},{"name":"Super Perfect Cell","pl":1900000000,"heal_fraction":1.0}]}]},
]

# Majin Buu Saga is intentionally held back until its campaign is authored.
STORY_SAGAS = [saga for saga in STORY_SAGAS if saga.get("id") != "buu_DISABLED"]

AI_BUDOKAI_NAMES = [
    "Bacterian", "Nam", "Giran", "King Chappa", "Panput", "Upa", "Mighty Mask",
    "Jewel", "Killa", "Idasa", "Spopovich", "Yamu", "Pintar", "Videl",
    "Olibu", "Torbie", "Chapuchai", "Froug", "Bora", "Ranfan",
]

# Dedicated commercial sub-areas and barber services in major settlements.
BARBER_NPCS = {}
for _planet_name, _planet_obj in PLANETS.items():
    for _area_name, _area_obj in _planet_obj.get("areas", {}).items():
        if _area_obj.get("kind") == "city":
            _sub = _area_obj.setdefault("sub_areas", [])
            _shop = f"{_area_name} Vendor Arcade"
            if _shop not in _sub: _sub.append(_shop)
            _barber_sub = f"{_area_name} Barber Salon"
            if _barber_sub not in _sub: _sub.append(_barber_sub)
            _barber_name = f"{_area_name} Barber"
            BARBER_NPCS[_barber_name] = {"role":"barber","hostile":False,"pl":50,"desc":"A professional stylist offering trims, restyles, and facial-hair grooming.","greeting":"Welcome. Looking for a trim, a complete restyle, or a sharper beard line?"}
            if _barber_name not in _area_obj.setdefault("npcs",[]): _area_obj["npcs"].append(_barber_name)
NPCS_DB.update(BARBER_NPCS)
NPCS_DB.setdefault("Ginger Town Citizen",{"role":"citizen","hostile":False,"pl":20,"desc":"A resident trying to rebuild a normal life in the shadow of recent events."})
NPCS_DB.setdefault("Ginger Town Merchant",{"role":"vendor","hostile":False,"pl":30,"items":list(FOOD_AND_DRINK_KEYS),"desc":"A local merchant selling everyday provisions."})

# Senzu Beans are no longer sold: Korin is their sole renewable source.
for _vendor_data in NPCS_DB.values():
    if _vendor_data.get("role") in ("vendor", "ship_vendor"):
        _vendor_data["items"] = [k for k in _vendor_data.get("items", []) if k != "senzu_bean"]
NPCS_DB.setdefault("Abandoned Security Drone",{"role":"enemy","hostile":True,"pl":180000000,"desc":"An automated Red Ribbon security unit still guarding the sealed mountain complex."})
NPCS_DB.setdefault("Red Ribbon Research Robot",{"role":"enemy","hostile":True,"pl":220000000,"desc":"A combat-capable laboratory automaton left behind after the facility was abandoned."})
for _planet_obj in PLANETS.values():
    for _area_name,_area_obj in _planet_obj.get("areas",{}).items():
        if _area_obj.get("kind") != "city": continue
        for _npc_name in _area_obj.get("npcs",[]):
            _nd=NPCS_DB.get(_npc_name,{})
            if _nd.get("role")=="vendor": _nd["sub_area"]=f"{_area_name} Vendor Arcade"
            elif _nd.get("role")=="barber": _nd["sub_area"]=f"{_area_name} Barber Salon"

# Expanded Gravitron and storage catalog at Capsule Corp / regional furniture dealers.
for _n,_d in NPCS_DB.items():
    if _n in ("Bulma", "Capsule Corp Vendor", "Capsule Corp HQ Vendor") or ("Furniture" in _n or "Furniture Maker" in _n):
        _d.setdefault("items",[]).extend(k for k in ITEMS_DB if (k.startswith("gravitron_") or k.startswith("storage_box_")) and k not in _d["items"])
for _n,_d in NPCS_DB.items():
    if _d.get("role")=="vendor" and ("Armory" in _n or "Smith" in _n or "Quartermaster" in _n):
        _d.setdefault("items",[]).extend(k for k in ("weighted_gear_5000","weighted_gear_20000","weighted_gear_50000") if k not in _d["items"])

# Bath-house furnishings and toiletries.
ITEMS_DB["bath_tub_item"] = {"name":"Deep Soaking Bath Tub","category":"furniture","price":2800,"desc":"Can be used for a private bath when installed in an owned home. Use the Take Bath action while in the same area."}
if "ALL_FURNITURE_KEYS" in globals() and "bath_tub_item" not in ALL_FURNITURE_KEYS:
    ALL_FURNITURE_KEYS.append("bath_tub_item")
for _vendor_name, _vendor_data in NPCS_DB.items():
    if _vendor_data.get("role") == "vendor" and "Furniture" in _vendor_name and "bath_tub_item" not in _vendor_data.setdefault("items",[]):
        _vendor_data["items"].append("bath_tub_item")
for _key, _name, _desc, _price, _scent in [
    ("soap_citrus","Citrus Blossom Soap","A bright citrus blossom bar that leaves a clean, sunlit fragrance.",45,"citrus blossom"),
    ("soap_sandalwood","Sandalwood Soap","A warm sandalwood soap with a calm, woody finish.",55,"sandalwood"),
    ("soap_mint","Mountain Mint Soap","A crisp mint soap with a cool, invigorating scent.",50,"mountain mint"),
    ("soap_rose","Rosewater Soap","A delicate rosewater bar with a soft floral fragrance.",60,"rosewater"),
    ("soap_ocean","Ocean Mineral Soap","A mineral-rich soap with a clean sea-breeze scent.",65,"ocean minerals"),
    ("shampoo_jasmine","Jasmine Silk Shampoo","A fragrant shampoo that leaves hair soft and lightly scented with jasmine.",75,"jasmine"),
    ("shampoo_herbal","Herbal Spring Shampoo","A restorative herbal shampoo with a fresh green scent.",70,"fresh herbs"),
    ("shampoo_vanilla","Vanilla Cream Shampoo","A rich shampoo with a gentle vanilla fragrance.",80,"vanilla cream"),
]:
    ITEMS_DB[_key]={"name":_name,"category":"bath_product","price":_price,"desc":_desc,"hygiene_restore":22 if "soap" in _key else 30,"scent":_scent}


# Setting-specific furniture descriptions; preserve each item's mechanical description beneath its flavor text.
FURNITURE_LORE = {
"bed_item":"A compact Capsule Corp sleep pod with a contoured mattress, insulated shell, and narrow amber status strip. Its quiet hum and climate control make it feel more like a private recovery suite than a bed.",
"futon_bed":"A traditional tatami futon laid over tightly woven rush mats, with a folded cotton quilt and a simple wooden pillow. Spare and humble, it suits the disciplined life of a martial artist.",
"royal_canopy_bed":"A broad bed framed by carved posts and flowing canopy curtains. Fine stitching, rich fabric, and a carefully layered mattress give the room the air of a royal guest chamber.",
"healing_pod":"A transparent medical capsule filled with softly illuminated restorative fluid, its panels tracking vital signs and regulating temperature. Fine bubbles drift around the occupant as diagnostic lights pulse steadily.",
"frieza_med_pod":"A sleek Frieza Force rejuvenation chamber of dark alloy and violet-lit glass. Its suspension fluid glows beneath the surface, while the control bank gives the device an intimidating clinical precision.",
"hot_tub_item":"A cedar soaking tub built from fitted staves, with a broad rim polished smooth by years of use. The wood releases a warm fragrance into the steam, turning a simple bath into a quiet retreat.",
"saiyan_bunk":"A compact berth modeled after a Saiyan space pod, with a reinforced frame, molded headrest, and rugged restraints for turbulent travel. Its practical design favors durability over softness.",
"cloud_hammock":"A buoyant hammock woven from pale, cloud-soft fibers and suspended in a gentle curve. It sways with the slightest movement, offering a weightless place to rest.",
"sofa_item":"A modular Capsule Corp lounge sofa upholstered in resilient plush fabric, with deep cushions and discreet storage seams. Its clean lines suit both a modern apartment and a well-used training residence.",
"leather_sectional":"A wide executive sectional wrapped in supple dark leather, with broad armrests and deep corner seating. Its generous proportions invite long conversations or a moment of recovery after a hard day.",
"training_dummy":"A heavily braced sparring dummy wrapped in layered, ki-resistant synthetic hide. Reinforced joints and old impact marks show where countless strikes have landed.",
"turtle_shell_rack":"A sturdy wooden rack displaying weighted turtle shells of several sizes, each polished by handling and marked with small training notches. It carries the unmistakable spirit of old-fashioned strength training.",
"sacred_water_urn":"An ornate stone urn carved with cloud motifs and fine lettering, its lid sealed with a small brass clasp. It is treated with quiet reverence, as though even empty it remembers the sacred water once held within.",
"z_sword_pedestal":"A squat pedestal of ancient Kai stone, veined with pale minerals and etched with symbols worn almost smooth by time. It is built to bear an immense blade and makes the surrounding space feel solemn.",
"mini_rosat_door":"A replica of the Hyperbolic Time Chamber entrance, fashioned from pale stone with a heavy lintel and austere geometric carvings. Its presence suggests impossible distances and hours beyond counting.",
"dining_table":"A broad, dark-wood dining table with thick legs and a surface built to survive enormous appetites. Its sturdy finish bears faint knife marks and heat rings from many lively meals.",
"banquet_table":"A monumental banquet table with a polished top, carved supports, and enough space for a gathering of warriors. Its scale is almost comical until the food arrives and every seat is claimed.",
"cooking_hearth":"An open camp hearth fitted with an iron roasting spit, heat stones, and a soot-darkened hood. The smell of woodsmoke seems to linger around it, evoking meals prepared after long journeys.",
"auto_chef_kitchen":"A sophisticated Capsule Corp kitchen with articulated prep arms, temperature-controlled burners, and a compact ingredient carousel. Its quiet indicators and spotless surfaces make elaborate meals seem effortless.",
"ajissa_tea_table":"A low tea station carved from smooth ajissa wood, with gently curved legs and a shallow tray for cups. Its natural grain and restrained design bring a calm, meditative quality to the room.",
"bookshelf_item":"A tall, well-used bookshelf crowded with martial manuals, annotated scrolls, and carefully stacked training journals. The spines are worn from frequent study, and loose notes mark passages worth revisiting.",
"roshi_magazine_rack":"A slightly crooked magazine rack filled with colorful periodicals and questionable reading material. Its casual, cluttered appearance feels entirely at home in a beachside retreat.",
"arcade_cab":"A brightly lit retro arcade cabinet with a chunky joystick, responsive buttons, and a glass screen showing a looping attract sequence. The casing is scuffed around the controls from enthusiastic competition.",
"trophy_case":"A glass-fronted trophy case edged in brushed gold, with adjustable shelves and soft interior lighting. Each medal and cup is displayed with deliberate care, turning victories into a quiet record of dedication.",
"holo_map_table":"A circular star-map table that projects a rotating three-dimensional view of nearby systems above its dark glass surface. Tiny markers drift between planets while the console emits a low, steady chime.",
"cc_supercomputer":"A Capsule Corp analytical mainframe built from stacked processors, cooling fins, and translucent data panels. Its screens fill with shifting graphs and diagnostic readouts, lending the room the atmosphere of a research laboratory.",
"dragon_ball_altar":"A ceremonial altar with seven shallow recesses arranged around a central engraved sigil. Its stone surface is polished and carefully maintained, inviting reverence rather than casual display.",
"ajissa_bonsai":"A miniature ajissa tree shaped with patient care, its delicate leaves branching above a shallow stone planter. The tiny landscape is serene and carefully balanced, a living reminder of Namek's quiet beauty.",
"lookout_pillars":"Tall white-marble pillars inspired by Kami's Lookout, their surfaces smooth except for subtle cloudwork near the capitals. They lend a room a sense of height and sacred stillness.",
"arm_wrestling_table":"A reinforced arm-wrestling table with a thick metal base, padded elbow rests, and a scarred central grip. It looks built to withstand more than friendly contests.",
"punch_machine":"A Budokai-style punching machine with a padded striking plate, bright score display, and a frame bolted firmly to the floor. Its casing bears old impact marks from fighters eager to test their strength.",
"ki_sensor_console":"A diagnostic console with concentric sensor rings, narrow readout screens, and calibration knobs. When powered, its indicators flicker in response to the faintest changes in ki pressure.",
"gravity_plate_mat":"A dense training mat made from layered weighted fibers, with reinforced edges and a textured surface for secure footing. It looks unassuming until the extra resistance makes every movement deliberate.",
"namek_stool":"A simple stool carved from pale Namekian wood, its rounded seat and sturdy legs shaped with clean, organic lines. The finish is smooth but intentionally unadorned.",
"capsule_fridge":"A high-capacity Capsule Corp refrigerator with a seamless insulated door and a cool blue display strip. Its adjustable shelves can accommodate everything from ordinary groceries to enormous leftovers.",
"saiyan_banner":"A heavy crimson-and-gold banner bearing the royal Saiyan crest, its fabric edged with reinforced stitching. It hangs with a commanding weight, making even a modest room feel like a warrior's hall.",
"capsule_lamp":"A floor lamp built around a floating holo-orb that casts a soft, even glow across the room. The light shifts subtly in brightness, giving the space a calm futuristic warmth.",
"zen_rock_garden":"A shallow garden tray filled with pale sand, carefully placed stones, and a miniature rake. The patterns can be redrawn whenever the mind needs a quiet task and a moment of stillness.",
"frieza_throne":"A hovering command chair with a sculpted back, smooth armored panels, and a restrained violet glow beneath its base. Its extravagant silhouette suggests authority and a taste for dramatic entrances.",
"weapon_rack":"A reinforced rack holding bo staffs, weighted poles, and practice weapons in orderly rows. The wood is nicked from use, and every slot has been shaped for a particular training tool.",
"radio_receiver":"A compact relay receiver with a telescoping antenna, secure frequency dials, and a small speaker grille. Its status lights blink patiently as it listens for distant transmissions.",
"herb_planter":"A long planter box filled with dark soil and carefully labeled medicinal herbs. Fresh green shoots rise between the leaves, bringing a hint of garden life and useful fragrance indoors.",
"crystal_chandelier":"A branching chandelier hung with clear crystal pieces that catch and scatter the light across the ceiling. Its polished fittings and delicate sparkle give the room a distinctly formal finish.",
"tatami_mat_set":"A fitted set of woven tatami mats with clean borders and a firm, springy surface. The faint scent of rush grass and precise arrangement make the area feel ready for practice or meditation.",
"iron_anvil":"A heavy blacksmith's anvil with a dark, well-worn face and a solid horn for shaping metal. Its surface is marked by countless hammer strikes, and the surrounding space seems to carry the smell of hot iron.",
"strategy_board":"A broad tactical board with movable markers, route lines, and a surface designed for repeated planning. It invites long discussions over formations, supply routes, and the next difficult battle.",
"tea_kettle_set":"A delicate porcelain kettle and matching cups arranged on a fitted serving tray. Fine painted details and a careful glaze make the set feel intended for an unhurried tea service.",
"ssj_statue":"A sculpted bust of a golden-haired warrior, cast with sharp features and a determined expression. The metallic finish catches the light along its hair and shoulders, turning the piece into a bold tribute to strength.",
"cloud_rug":"A thick, pale rug patterned with soft cloud shapes and a deep, springy pile. It cushions each step and adds a playful contrast to more severe training-room furnishings.",
"holo_tv":"A wide Capsule Corp holo-screen that projects crisp images just above its slim frame. Its picture remains bright from across the room, while the dark casing nearly disappears when switched off.",
"med_cabinet":"A clean-lined medical cabinet with labeled drawers for bandages, antiseptics, and emergency supplies. Its contents are arranged for quick access, suggesting someone in the household takes preparation seriously.",
"kai_bell":"A temple bell cast from pale alloy, suspended from a carved wooden frame. Its deep, resonant note is said to carry through the quietest halls and call the mind back to stillness.",
"star_globe":"A rotating celestial globe marked with constellations, planetary paths, and distant systems. Fine engraved lines catch the light as the sphere turns, making the universe feel close enough to study by hand.",
"workout_bench":"A heavy press bench with a reinforced steel frame, textured grips, and thickly padded support. It is built for serious strength work and shows the small scuffs of regular use.",
"bath_tub_item":"A deep cedar soaking tub built from fitted staves, with a broad rim and a smooth interior large enough for full immersion. Warm steam gathers above the water while the cedar releases a gentle fragrance, making it a centerpiece for a private bathing room.",
}
for _fkey in ALL_FURNITURE_KEYS:
    _fitem = ITEMS_DB.get(_fkey)
    if not _fitem: continue
    _mechanics = _fitem.get("desc", "")
    _mechanics = _mechanics.split(" Its finish, proportions, and materials are chosen to give a home a lived-in sense of warmth and character.")[0]
    _lore = FURNITURE_LORE.get(_fkey, f"A carefully crafted {_fitem['name'].lower()}, selected to bring texture and personality to its surroundings.")
    _fitem["desc"] = _lore + ("\n\n" + _mechanics if _mechanics else "")

# Armor vendors carry only the introductory tiers. Higher tiers are earned in combat or sagas.
for _vendor_name, _set_key in (("Bulma", "capsule"), ("Saiyan Armory Smith", "saiyan"),
                               ("East City Merchant", "gi"), ("Yardrat Supply Elder", "yardrat"),
                               ("Cloud Baker", "kai")):
    if _vendor_name in NPCS_DB and NPCS_DB[_vendor_name].get("role") == "vendor":
        _stock = NPCS_DB[_vendor_name].setdefault("items", [])
        _stock[:] = [k for k in _stock if not (k in ITEMS_DB and ITEMS_DB[k].get("category") == "armor")]
        _stock.extend(k for k in ARMOR_ITEM_KEYS[_set_key] if ITEMS_DB[k]["armor_tier"] <= 3)

# Clothing boutiques provide all undergarment options as wearable equipment.
_underwear_stock = [k for k,v in ITEMS_DB.items() if v.get("category") == "underwear"]
NPCS_DB["West City Clothing Boutique"] = {"role":"vendor","hostile":False,"pl":100,"desc":"A well-appointed clothing boutique carrying everyday undergarments, performance wear, and coordinated lingerie sets.","items":list(_underwear_stock),"greeting":"Welcome. We carry practical training layers and more refined undergarments alike."}
NPCS_DB["Central City Fashion House"] = {"role":"vendor","hostile":False,"pl":150,"desc":"A fashionable Central City outfitter with a broad selection of undergarments, bras, and coordinated sets.","items":list(_underwear_stock),"greeting":"Find something comfortable for training or something a little more elegant."}
for _city, _boutique in (("West City","West City Clothing Boutique"),("Central City","Central City Fashion House")):
    if _city in PLANETS.get("Earth",{}).get("areas",{}):
        PLANETS["Earth"]["areas"][_city].setdefault("npcs",[]).append(_boutique)

# Strip Power Level annotations from NPC display names; PL remains in NPC data for sensing/combat.
for _npc_key in list(NPCS_DB):
    _clean_name = re.sub(r"\s*\(PL:?\s*[\d,]+\)", "", _npc_key, flags=re.I).strip()
    if _clean_name != _npc_key and _clean_name not in NPCS_DB:
        NPCS_DB[_clean_name] = NPCS_DB.pop(_npc_key)
        for _planet in PLANETS.values():
            for _area in _planet.get("areas", {}).values():
                _area["npcs"] = [_clean_name if _n == _npc_key else _n for _n in _area.get("npcs", [])]


INVASION_FIRST_NAMES = [
    "Zorgon", "Kaelor", "Vexis", "Malakor", "Tarrak", "Nyxia", "Dreadon", "Xylar",
    "Kryos", "Balthor", "Zelira", "Vorgath", "Raxus", "Sorenna", "Kragor",
    "Draxion", "Velkara", "Threx", "Morvane", "Zyphor", "Kaelith", "Ravok",
    "Nexara", "Vorren", "Azrath", "Kalthus", "Xandria", "Dravik", "Ophira",
    "Zorvex", "Maldrake", "Veyra", "Korvath", "Sylthar", "Brontis", "Nyxar",
    "Tazira", "Gorvex", "Aethon",
]
INVASION_TITLES = [
    "the Conqueror", "the Planet-Breaker", "the Void Raider", "the Crimson Tyrant",
    "the Star Ravager", "the Warlord", "the Merciless", "the Galaxy Scourge",
]


# Each inhabited city receives a bath-house attendant and public bath facility.
for _planet_name, _planet_data in PLANETS.items():
    for _area_name, _area_data in _planet_data.get("areas", {}).items():
        if _area_data.get("kind") in ("city", "town", "capital", "village"):
            _bath_npc = f"{_area_name} Bath House Attendant"
            NPCS_DB.setdefault(_bath_npc, {"role":"bathhouse","hostile":False,"pl":100,"desc":f"An attendant at the {_area_name} public bath house, maintaining separate bathing halls and a shared all-genders bathing pool.","items":["soap_citrus","soap_sandalwood","soap_mint","soap_rose","soap_ocean","shampoo_jasmine","shampoo_herbal","shampoo_vanilla"],"greeting":"Welcome. We offer private changing rooms, separate bathing halls, and a shared bath."})
            if _bath_npc not in _area_data.setdefault("npcs", []):
                _area_data["npcs"].append(_bath_npc)
            _bath_sub = f"{_area_name} Public Bath House"
            if _bath_sub not in _area_data.setdefault("sub_areas", []):
                _area_data["sub_areas"].append(_bath_sub)
            NPCS_DB[_bath_npc]["bath_sub_area"] = _bath_sub

# Every vendor gets a dedicated shop interior, including vendors in towns and villages.
for _planet_name, _planet_data in PLANETS.items():
    for _area_name, _area_data in _planet_data.get("areas", {}).items():
        _npcs = list(_area_data.get("npcs", []))
        for _npc_name in _npcs:
            _nd = NPCS_DB.get(_npc_name, {})
            if _nd.get("role") not in ("vendor", "ship_vendor"):
                continue
            _shop_sub = f"{_npc_name} Shop"
            if _shop_sub not in _area_data.setdefault("sub_areas", []):
                _area_data["sub_areas"].append(_shop_sub)
            _nd["sub_area"] = _shop_sub

class ToolTip:
    def __init__(self, widget, text_fn):
        self.widget = widget
        self.text_fn = text_fn
        self.tip_win = None
        widget.bind("<Enter>", self.show)
        widget.bind("<Leave>", self.hide)
        widget.bind("<Destroy>", self.hide)

    def show(self, _evt=None):
        if self.tip_win:
            return
        txt = self.text_fn() if callable(self.text_fn) else str(self.text_fn)
        if not txt:
            return
        x = self.widget.winfo_rootx() + 16
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        lbl = tk.Label(
            tw,
            text=txt,
            justify=tk.LEFT,
            background="#0f172a",
            foreground="#f8fafc",
            relief=tk.SOLID,
            borderwidth=1,
            font=("Segoe UI", 9),
            padx=8,
            pady=5,
            wraplength=320,
        )
        lbl.pack()
        self.tip_win = tw

    def hide(self, _evt=None):
        if self.tip_win:
            try:
                self.tip_win.destroy()
            except Exception:
                pass
            self.tip_win = None


def generate_portrait_image(seed_text, out_path):
    if not HAS_PIL:
        return ""
    try:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        h = hashlib.sha256(seed_text.encode("utf-8")).digest()
        bg_col = (20 + h[0] % 60, 24 + h[1] % 60, 40 + h[2] % 70)
        ring_col = (140 + h[3] % 115, 90 + h[4] % 140, 40 + h[5] % 180)
        img = Image.new("RGB", (128, 128), bg_col)
        draw = ImageDraw.Draw(img)
        draw.ellipse((14, 14, 114, 114), outline=ring_col, width=4)
        draw.ellipse((34, 30, 94, 90), fill=(min(255, bg_col[0] + 45), min(255, bg_col[1] + 45), min(255, bg_col[2] + 45)), outline=ring_col, width=2)
        for i in range(6):
            ang = (i / 6.0) * 6.28318
            x2 = int(64 + math.cos(ang) * 52)
            y2 = int(64 + math.sin(ang) * 52)
            draw.line((64, 64, x2, y2), fill=ring_col, width=2)
        img.save(out_path)
        return out_path
    except Exception:
        return ""


PLANET_DAY_LENGTHS = {"Earth":3600, "Namek":5400, "Vegeta":2700, "King Kai's Planet":3600, "Otherworld":3600, "Sacred World of the Kais":7200}
MONTH_NAMES = ["January","February","March","April","May","June","July","August","September","October","November","December"]

def world_calendar(state, planet, now=None):
    """Earth's accelerated day clock; game Age advances only with the real calendar year."""
    now = time.time() if now is None else float(now)
    anchor = float(state.get("world_clock_anchor", now))
    elapsed = max(0.0, now-anchor)
    earth_days = int(elapsed // 3600)
    # 30-day months keep the setting's calendar compact and predictable.
    month_idx = (earth_days // 30) % 12
    day = (earth_days % 30) + 1
    real_year_anchor = int(state.get("world_real_year_anchor", time.localtime(anchor).tm_year))
    age_year = int(state.get("world_age_start", 761)) + max(0, time.localtime(now).tm_year-real_year_anchor)
    day_seconds = float(PLANET_DAY_LENGTHS.get(planet, 3600))
    local_seconds = elapsed % day_seconds
    local_hour = int((local_seconds/day_seconds)*24)
    if local_hour < 5: phase = "Night"
    elif local_hour < 8: phase = "Morning"
    elif local_hour < 12: phase = "Noon"
    elif local_hour < 16: phase = "Afternoon"
    elif local_hour < 19: phase = "Evening"
    elif local_hour < 21: phase = "Dusk"
    else: phase = "Night"
    return {"month":MONTH_NAMES[month_idx],"month_num":month_idx+1,"day":day,"age_year":age_year,"hour":local_hour,"minute":int(((local_seconds/day_seconds)*24*60)%60),"phase":phase,"earth_days":earth_days}


def get_max_hp(char):
    eff = get_effective_stats(char)
    return max(120, int(eff["vit"] * 6 + char.get("level", 1) * 35))


def get_max_ki(char):
    eff = get_effective_stats(char)
    return max(100, int(80 + eff["ki"] * 1.2 + char.get("level", 1) * 10))


def get_max_stamina(char):
    eff = get_effective_stats(char)
    return max(100, int(80 + (eff["vit"] + eff["spd"]) * 0.6 + char.get("level", 1) * 10))



# Healing chambers: four escalating home-installation tiers.
for _tier in range(1,5):
    _key=f"healing_chamber_t{_tier}"
    ITEMS_DB[_key]={"name":f"Healing Chamber Tier {_tier}","category":"furniture","price":25000*_tier*_tier,"desc":f"A medical regeneration pod with Tier {_tier} bio-restorative systems. Use Healing Chamber while inside your home."}
    if _key not in ALL_FURNITURE_KEYS: ALL_FURNITURE_KEYS.append(_key)
PLANETS.setdefault("Vegeta",{}).setdefault("areas",{}).setdefault("Vegeta Royal District",{"npcs":[],"desc":"The guarded administrative heart of the Saiyan capital."})
PLANETS["Vegeta"]["areas"].setdefault("Vegeta Royal District",{"npcs":[],"desc":"The guarded administrative heart of the Saiyan capital."}).setdefault("sub_areas",{})["Vegeta Healing Chamber"]={"npcs":["Healing Chamber Technician"],"desc":"A Saiyan medical facility lined with regeneration pods. Purchase field dressings, regenerative therapy, and advanced cellular restoration, or rest in a healing chamber."}
NPCS_DB.setdefault("Healing Chamber Technician",{"role":"info","hostile":False,"pl":500,"sub_area":"Vegeta Healing Chamber","greeting":"The pods are ready. Rest inside and let the regeneration systems work."})

def ensure_char_defaults(ch):
    if ch.get("race") in ("Frost Demon (Arcosian)", "Frost Demon", "Arcosian"):
        ch["race"] = "Frieza's Race"
    if ch.get("race") in ("Yardratian", "Tuffle"):
        ch["race"] = "Earthling"
    ch.setdefault("character_uid", uuid.uuid4().hex)
    ch.setdefault("equipped", {})
    for _slot in ("scouter", "weights", "mount", "fusion_item", "armor_torso", "armor_feet", "armor_hands", "armor_head", "underwear", "bra"):
        ch["equipped"].setdefault(_slot, None)
    ch.setdefault("armor_durability", {})
    if "alignment" not in ch:
        _karma = int(ch.get("karma", 25))
        ch["alignment"] = "Good" if _karma >= 50 else ("Evil" if _karma <= 0 else "Neutral")
    ch.setdefault("facial_hair", "Clean-shaven")
    ch.setdefault("hair_growth", 0.0)
    ch.setdefault("birth_month", 1)
    ch.setdefault("birth_day", 1)
    ch.setdefault("birth_age_year", 761)
    ch.setdefault("injury_map", {part: [] for part in ("Head", "Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg", "Tail")})
    ch.setdefault("kaioken_mastery", 0)
    ch.setdefault("kaioken_multiplier", 1)
    ch.setdefault("zenkai_uses", 0)
    ch.setdefault("cold_tyranny_stacks", 0)
    if ch.get("race") in RACES:
        _current_racials = list(RACES[ch["race"]].get("racials", []))
        for _parent_race in ch.get("parents", []):
            for _trait in RACES.get(_parent_race, {}).get("racials", []):
                if _trait not in _current_racials: _current_racials.append(_trait)
        ch["racials"] = _current_racials
        _racial_starters = {"Namekian":["Regenerate Limb"],"Bio-Android":["Regenerate Limb"],"Majin":["Elastic Reform","Putty Absorption"],"Kai / Supreme Kai":["Sense","Sacred Healing"],"Cerealian":["Keen Sensory Sight"],"Android":["Absorb"],"Bio-Android":["Regenerate Limb","Absorb with Tail"]}
        for _skill in _racial_starters.get(ch["race"], []):
            if _skill not in ch.setdefault("skills", []): ch["skills"].append(_skill)
            ch.setdefault("skill_mastery", {}).setdefault(_skill, 1)
    ch.setdefault("zenkai_uses", 0)
    ch.setdefault("cold_tyranny_stacks", 0)
    ch.setdefault("hygiene", 100.0)
    ch.setdefault("bathing_until", 0.0)
    ch.setdefault("bath_scent", "")
    ch.setdefault("bath_scent_until", 0.0)
    ch.setdefault("bath_house_planet", None)
    ch.setdefault("bath_house_area", None)
    ch.setdefault("underwear_durability", {})
    _race_appearance = {
        "Saiyan":{"hair_style":"Spiky","hair_color":"Black","height":"Average","build":"Athletic","breast_size":"Average","skin_color":"Tan","eye_color":"Black"},
        "Half-Saiyan":{"hair_style":"Short, natural","hair_color":"Black","height":"Average","build":"Athletic","breast_size":"Average","skin_color":"Fair","eye_color":"Black"},
        "Namekian":{"height":"Tall","build":"Lithe","breast_size":"Average","skin_color":"Green","eye_color":"Black","antenna_style":"Slender"},
        "Frieza's Race":{"height":"Average","build":"Lithe","breast_size":"Average","skin_color":"White","eye_color":"Red","horn_style":"Swept-back","horn_size":"Average"},
        "Majin":{"height":"Average","build":"Voluptuous","breast_size":"Average","skin_color":"Pink","eye_color":"Black"},
        "Bio-Android":{"height":"Tall","build":"Athletic","breast_size":"Average","skin_color":"Pale green","eye_color":"Red"},
        "Android":{"hair_style":"Short, natural","hair_color":"Black","height":"Average","build":"Athletic","breast_size":"Average","skin_color":"Fair","eye_color":"Brown"},
    }.get(ch.get("race"), {"hair_style":"Short, natural","hair_color":"Black","height":"Average","build":"Athletic","breast_size":"Average","skin_color":"Fair","eye_color":"Brown"})
    if not isinstance(ch.get("appearance"), dict):
        ch["appearance"] = dict(_race_appearance)
    else:
        for _appearance_key, _appearance_value in _race_appearance.items():
            ch["appearance"].setdefault(_appearance_key, _appearance_value)
    ch["age"] = max(18.0, float(ch.get("age",18.0)))
    ch["power_up_active"] = False
    ch.setdefault("npc_kills", 0)
    ch.setdefault("player_kills", 0)
    ch.setdefault("active_saga_id", "raditz")
    ch.setdefault("saga_stage_index", 0)
    ch.setdefault("completed_sagas", [])
    ch.setdefault("travel_until", 0.0)
    ch.setdefault("travel_dest_planet", None)
    ch.setdefault("travel_dest_area", None)
    ch.setdefault("owned_properties", [])
    if ch.get("home_tier") and ch.get("home_area") and not ch["owned_properties"]:
        ch["owned_properties"].append({
            "id": f"{ch['home_planet']}:{ch['home_area']}:{ch.get('home_unit') or 'Home'}",
            "tier": ch["home_tier"],
            "planet": ch["home_planet"],
            "area": ch["home_area"],
            "unit": ch.get("home_unit") or "Home",
            "furniture": list(ch.get("furniture") or []),
            "gravitron": ch.get("home_gravitron"),
        })
    m_hp = get_max_hp(ch)
    m_ki = get_max_ki(ch)
    m_st = get_max_stamina(ch)
    ch.setdefault("hp", m_hp)
    ch.setdefault("ki_pool", m_ki)
    ch.setdefault("stamina_pool", m_st)
    ch["hp"] = min(m_hp, max(0, ch["hp"]))
    ch["ki_pool"] = min(m_ki, max(0, ch["ki_pool"]))
    ch["stamina_pool"] = min(m_st, max(0, ch["stamina_pool"]))


def new_character(name="Fighter", race="Earthling", gender=None, personality="determined and honorable", bio="A fighter walking the path of martial mastery.", parents=None):
    r_info = RACES[race]
    valid_genders = r_info["genders"]
    chosen_gender = gender if gender in valid_genders else valid_genders[0]
    racials = list(r_info["racials"])
    if parents:
        for p_race in parents:
            for r in RACES.get(p_race, {}).get("racials", []):
                if r not in racials:
                    racials.append(r)

    starter_skills = ["Punch", "Kick"]
    if race == "Android":
        starter_skills.append("Absorb")
    if race in ("Namekian", "Bio-Android"):
        starter_skills.append("Regenerate Limb")
    if race == "Majin":
        starter_skills.extend(["Elastic Reform", "Putty Absorption"])
    if race == "Kai / Supreme Kai":
        starter_skills.extend(["Sense", "Sacred Healing"])
    if race == "Cerealian":
        starter_skills.append("Keen Sensory Sight")
    if race == "Bio-Android":
        starter_skills.append("Absorb with Tail")
    mastery = {sk: 1 for sk in starter_skills}
    tf_mastery = {}
    for t_name, _req, _mult in r_info.get("transforms", []):
        tf_mastery[t_name] = 0

    ch = {
        "name": name,
        "race": race,
        "gender": chosen_gender,
        "personality": personality.strip() or "determined and honorable",
        "bio": bio.strip() or "A fighter seeking greater strength.",
        "parents": parents or [],
        "age": 18.0,
        "birth_month": 1,
        "facial_hair": "Clean-shaven",
        "hair_growth": 0.0,
        "birth_day": 1,
        "birth_age_year": 761,
        "born_ts": time.time(),
        "injury_map": {part: [] for part in ("Head", "Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg", "Tail")},
        "kaioken_mastery": 0,
        "kaioken_multiplier": 1,
        "zenkai_uses": 0, "cold_tyranny_stacks": 0,
        "alive": True,
        "last_death_loc": None,
        "karma": 25,
        "alignment": "Neutral",
        "tournament_wins": 0,
        "npc_kills": 0,
        "player_kills": 0,
        "level": 1,
        "xp": 0,
        "absorbed_pl": 0,
        "stat_points": 0,
        "stats": {"str": 25, "vit": 25, "ki": 25, "spd": 25},
        "racials": racials,
        "skills": starter_skills,
        "skill_mastery": mastery,
        "transform_mastery": tf_mastery,
        "suppressed_active": False,
        "power_up_active": False,
        "injuries": [],
        "equipped": {
            "scouter": None, "weights": None, "mount": None, "fusion_item": None,
            "armor_torso": None, "armor_feet": None, "armor_hands": None, "armor_head": None,
            "underwear": None, "bra": None,
        },
        "armor_durability": {},
        "inventory": {},
        "zeni": 15000,
        "hunger": 100,
        "thirst": 100,
        "sleep": 100,
        "hygiene": 100.0,
        "bathing_until": 0.0,
        "bath_scent": "",
        "bath_scent_until": 0.0,
        "appearance": {"hair_style":"Short, natural", "hair_color":"Black", "height":"Average", "build":"Athletic", "breast_size":"Average", "skin_color":"Natural", "eye_color":"Brown", "horn_style":"None", "horn_size":"None", "antenna_style":"None"},
        "hp": 185,
        "ki_pool": 120,
        "stamina_pool": 120,
        "planet": "Earth",
        "area": "West City",
        "sub_area": None,
        "ship": None,
        "ship_gravitron": None,
        "travel_until": 0.0,
        "travel_dest_planet": None,
        "travel_dest_area": None,
        "home_tier": None,
        "home_planet": None,
        "home_area": None,
        "home_unit": None,
        "home_gravitron": None,
        "home_gravity_enabled": False,
        "home_storage": {},
        "furniture": [],
        "owned_properties": [],
        "fused_with": None,
        "active_transform": None,
        "saga_index": 0,
        "active_saga_id": "raditz",
        "saga_stage_index": 0,
        "completed_sagas": [],
        "portrait_path": "",
        "active_controlled": True,
    }
    ensure_char_defaults(ch)
    return ch


def get_effective_stats(char):
    base = char.get("stats", {"str": 25, "vit": 25, "ki": 25, "spd": 25})
    eff = {k: float(v) for k, v in base.items()}
    active = char.get("active_transform")
    _cold = min(5, max(0, int(char.get("cold_tyranny_stacks", 0)))) if char.get("race") == "Frieza's Race" else 0
    _racial_mult = (1.01 ** _cold)
    for _k in ("str", "vit", "ki", "spd"):
        eff[_k] *= _racial_mult
    injury_map=char.get("injury_map",{}) or {}
    if any(x.get("type")=="Broken Bone" for x in injury_map.get("Left Arm",[])+injury_map.get("Right Arm",[])):
        eff["str"] *= 0.82
    if any(x.get("type")=="Broken Bone" for x in injury_map.get("Left Leg",[])+injury_map.get("Right Leg",[])):
        eff["spd"] *= 0.78
    if any(x.get("type")=="Severed Limb" for x in injury_map.get("Left Arm",[])+injury_map.get("Right Arm",[])):
        eff["str"] *= 0.55
    if any(x.get("type")=="Severed Limb" for x in injury_map.get("Left Leg",[])+injury_map.get("Right Leg",[])):
        eff["spd"] *= 0.55
    if any(x.get("type")=="Broken Bone" for x in injury_map.get("Torso",[])):
        eff["vit"] *= 0.78
    if active:
        for form_name, _req, form_mult in RACES.get(char.get("race"), {}).get("transforms", []):
            if form_name == active:
                mastery = max(0, min(100, int(char.get("transform_mastery", {}).get(active, 10))))
                mastery_mult = 0.75 + (mastery / 100.0) * 0.35
                total_mult = form_mult * mastery_mult
                for k in ("str", "vit", "ki", "spd"):
                    eff[k] *= total_mult
                break
    return {k: max(1, int(round(v))) for k, v in eff.items()}


def compute_pl(char, ignore_suppression=False):
    s = get_effective_stats(char)
    r_info = RACES.get(char["race"], {})
    train_pl_mult = r_info.get("train_pl_mult", 1.0)
    base = ((s["str"] * 1.1 + s["vit"] * 1.1 + s["ki"] * 1.1 + s["spd"] * 0.7) * train_pl_mult) + char.get("absorbed_pl", 0)
    level_mult = 1.0 + (char["level"] - 1) * 0.15
    hybrid_bonus = 1.25 if char["race"] == "Half-Saiyan" else 1.0
    inj_pen = max(0.45, 1.0 - 0.12 * len(char.get("injuries", [])))
    pl = base * level_mult * hybrid_bonus * inj_pen

    if not ignore_suppression and char.get("suppressed_active"):
        sup_m = char.get("skill_mastery", {}).get("Suppress", 10)
        mask_factor = max(0.08, 0.35 - (sup_m / 100.0) * 0.25)
        pl *= mask_factor

    return max(1, int(round(pl)))


def get_equipped_weight_kg(char):
    w_key = char.get("equipped", {}).get("weights")
    if w_key and w_key in ITEMS_DB:
        return ITEMS_DB[w_key].get("weight_kg", 0)
    return 0


def get_xp_bonus(char):
    if not char.get("alive", True):
        return 1.0
    r_mult = RACES.get(char["race"], {}).get("train_xp_mult", 1.0)
    bonus = 1.0
    if char["hunger"] >= 50:
        bonus += 0.10
    if char["thirst"] >= 50:
        bonus += 0.10
    if char["sleep"] >= 50:
        bonus += 0.10
    return bonus * r_mult


class DBUJ3App:
    def __init__(self, root):
        self.root = root
        self.root.title(GAME_TITLE)
        self.root.geometry("1520x940")
        self.root.configure(bg="#0c101a")
        try:
            _icon_path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "four_star_dragon_ball.png")
            if HAS_PIL and os.path.exists(_icon_path):
                _icon=Image.open(_icon_path).resize((64,64))
                self._app_icon=ImageTk.PhotoImage(_icon)
                self.root.iconphoto(True,self._app_icon)
        except Exception: pass

        self.portrait_img = None
        self._portrait_cache = None
        self.info_modal_img = None
        self.inv_item_keys = []
        self.pending_combo = {}
        self.net_role = "solo"
        self.net_sock = None
        self.net_clients = []
        self.net_lock = threading.RLock()
        self.net_send_lock = threading.RLock()
        self.net_conn_sessions = {}
        self.net_conn_challenges = {}
        self.net_password = ""
        self.net_ssl_context = None
        self.net_players = {}
        self.net_session_id = "local"
        self.net_pending_challenges = {}
        self.net_pending_invites = {}
        self.net_parties = {}
        self._remote_defense_pending = None
        self.online_player_count = 1
        self.party_members = []
        self.active_battle = None
        self.active_combat_win = None
        self._defense_pending = False
        self.combat_attack_buttons = []

        self.is_resting = False
        self.is_training = False
        self.last_train_tick = 0.0
        self.blackout_until = 0.0

        self.budokai_slot_index = None
        self.budokai_registered_players = []
        self.budokai_completed_for_slot = False

        self.state = self.load_state()
        self.state.setdefault("player_uid", uuid.uuid4().hex)
        for ch in self.state.get("characters", []):
            ensure_char_defaults(ch)
            ch.setdefault("player_uid", self.state["player_uid"])
            if ch.get("player_uid") == self.state["player_uid"]:
                ch["owner_session_id"] = "host"
            else:
                ch["owner_session_id"] = f"offline:{ch.get('player_uid')}"
                ch["online"] = False
        self._ensure_dragonballs_scattered()

        self.has_created_char = len(self.state["characters"]) > 0
        self.active_idx = self.state.get("active_idx", 0)
        if self.has_created_char:
            self.active_idx = max(0, min(self.active_idx, len(self.state["characters"]) - 1))
            local_indices=[i for i,ch in enumerate(self.state.get("characters",[])) if ch.get("player_uid")==self.state["player_uid"]]
            if local_indices and self.active_idx not in local_indices:
                self.active_idx=local_indices[0]
            # Persist the initial crop clock so restarting the game cannot reset its 30-minute cycle.
            self.save_state()

        self.apply_theme()
        self.build_ui()

        self.show_main_menu()

        self.root.after(1000, self.tick_loop)

    def apply_theme(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        bg = "#0c101a"
        panel = "#141b2b"
        card = "#1b2438"
        field_bg = "#182033"
        fg = "#f8fafc"
        accent = "#f59e0b"

        style.configure(".", background=bg, foreground=fg, fieldbackground=field_bg, troughcolor="#090d16")
        style.configure("TFrame", background=bg)
        style.configure("Card.TFrame", background=card)
        style.configure("TLabel", background=bg, foreground=fg, font=("Segoe UI", 9))
        style.configure("Card.TLabel", background=card, foreground=fg, font=("Segoe UI", 9))
        style.configure("TLabelframe", background=panel, foreground=accent, font=("Segoe UI", 9, "bold"), relief="groove", borderwidth=2)
        style.configure("TLabelframe.Label", background=panel, foreground=accent, font=("Segoe UI", 9, "bold"))
        style.configure("TButton", background="#24304a", foreground="#f8fafc", font=("Segoe UI", 9, "bold"), padding=[7, 4])
        style.map("TButton", background=[("active", "#36486e"), ("disabled", "#151b29")], foreground=[("disabled", "#64748b")])
        style.configure("Accent.TButton", background="#f59e0b", foreground="#0f172a", font=("Segoe UI", 9, "bold"), padding=[8, 4])
        style.map("Accent.TButton", background=[("active", "#fbbf24")])
        style.configure("Danger.TButton", background="#dc2626", foreground="#f8fafc", font=("Segoe UI", 9, "bold"), padding=[7, 4])
        style.map("Danger.TButton", background=[("active", "#ef4444")])

        # Match the Area Entities tab: dark slate rows, bright text, gold headings.
        style.configure("Entity.Treeview", background="#101726", foreground="#f8fafc", fieldbackground="#101726", rowheight=26, font=("Segoe UI", 9), borderwidth=0)
        style.configure("Entity.Treeview.Heading", background="#1e293b", foreground="#fbbf24", font=("Segoe UI", 9, "bold"), relief="flat")
        style.map("Entity.Treeview", background=[("selected", "#f59e0b")], foreground=[("selected", "#0f172a")])
        style.map("Entity.Treeview.Heading", background=[("active", "#334155")])

        style.configure(
            "TCombobox",
            fieldbackground="#182033",
            background="#26324d",
            foreground="#f8fafc",
            selectbackground="#182033",
            selectforeground="#f8fafc",
            arrowcolor="#fbbf24",
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", "#182033"), ("focus", "#182033")],
            foreground=[("readonly", "#f8fafc"), ("focus", "#f8fafc")],
            selectbackground=[("readonly", "#182033"), ("focus", "#182033")],
            selectforeground=[("readonly", "#f8fafc"), ("focus", "#f8fafc")],
        )
        style.configure("TNotebook", background=bg, borderwidth=0)
        style.configure("TNotebook.Tab", background="#182033", foreground="#cbd5e1", padding=[11, 6], font=("Segoe UI", 9, "bold"))
        style.map("TNotebook.Tab", background=[("selected", "#f59e0b")], foreground=[("selected", "#0f172a")])

        self.root.option_add("*TCombobox*Listbox.background", "#182033")
        self.root.option_add("*TCombobox*Listbox.foreground", "#f8fafc")
        self.root.option_add("*TCombobox*Listbox.selectBackground", "#f59e0b")
        self.root.option_add("*TCombobox*Listbox.selectForeground", "#0f172a")

    def load_state(self):
        if os.path.exists(SAVE_FILE):
            try:
                with open(SAVE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict) and isinstance(data.get("characters"), list):
                    data.setdefault("world_age_start", 761)
                    data.setdefault("world_clock_anchor", time.time())
                    data.setdefault("world_real_year_anchor", time.localtime().tm_year)
                    data.setdefault("dead_npcs", {})
                    data.setdefault("dropped_items", [])
                    data.setdefault("chat_messages", [])
                    data.setdefault("apartments_owned", {})
                    data.setdefault("apartments_locked", {})
                    data.setdefault("houses_owned", {})
                    data.setdefault("mansions_owned", {})
                    data.setdefault("budokai_champion", "None Yet")
                    data.setdefault("invasion_boss", None)
                    data.setdefault("last_invasion_slot", -1)
                    data.setdefault("korin_senzu_stock", 0)
                    data.setdefault("korin_senzu_next_at", time.time() + 1800.0)
                    data.setdefault("dragonballs", {
                        "earth": {"spread_until": 0.0, "locations": {}},
                        "namek": {"spread_until": 0.0, "locations": {}},
                    })
                    return data
            except Exception:
                pass
        return {
            "active_idx": 0,
            "world_age_start": 761,
            "world_clock_anchor": time.time(),
            "world_real_year_anchor": time.localtime().tm_year,
            "characters": [],
            "world_damage": {},
            "planet_destroyed": {},
            "dead_npcs": {},
            "dropped_items": [],
            "chat_messages": [],
            "apartments_owned": {},
            "apartments_locked": {},
            "houses_owned": {},
            "mansions_owned": {},
            "budokai_champion": "None Yet",
            "invasion_boss": None,
            "last_invasion_slot": -1,
            "korin_senzu_stock": 0,
            "korin_senzu_next_at": time.time() + 1800.0,
            "dragonballs": {
                "earth": {"spread_until": 0.0, "inactive_until": 0.0, "pending_scatter": False, "locations": {}},
                "namek": {"spread_until": 0.0, "inactive_until": 0.0, "pending_scatter": False, "locations": {}},
            },
        }

    def _scatter_dragonball_set(self, db_set):
        planet_name = "Earth" if db_set == "earth" else "Namek"
        valid_areas = [
            a for a in PLANETS[planet_name]["areas"].keys()
            if not self.is_location_destroyed(planet_name, a)
        ]
        if not valid_areas:
            valid_areas = list(PLANETS[planet_name]["areas"].keys())
        locs = {}
        for star in range(1, 8):
            locs[str(star)] = random.choice(valid_areas)
        self.state.setdefault("dragonballs", {}).setdefault(db_set, {})["locations"] = locs

    def _ensure_dragonballs_scattered(self):
        for db_set in ("earth", "namek"):
            db_obj = self.state.setdefault("dragonballs", {}).setdefault(db_set, {"spread_until": 0.0, "inactive_until": 0.0, "pending_scatter": False, "locations": {}})
            db_obj.setdefault("inactive_until", db_obj.get("spread_until", 0.0))
            db_obj.setdefault("pending_scatter", False)
            if db_obj.get("pending_scatter"):
                db_obj["locations"] = {}
                continue
            locs = db_obj.get("locations") or {}
            planet_name = "Earth" if db_set == "earth" else "Namek"
            valid_areas = set(PLANETS[planet_name]["areas"].keys())
            if len(locs) < 7 or any(v not in valid_areas for v in locs.values()):
                self._scatter_dragonball_set(db_set)

    def _update_dragonball_timers(self, now=None):
        now = time.time() if now is None else now
        changed = False
        for db_set in ("earth", "namek"):
            obj = self.state.setdefault("dragonballs", {}).setdefault(db_set, {"spread_until": 0.0, "inactive_until": 0.0, "pending_scatter": False, "locations": {}})
            if obj.get("pending_scatter") and now >= float(obj.get("inactive_until", obj.get("spread_until", 0.0))):
                self._scatter_dragonball_set(db_set)
                obj["pending_scatter"] = False
                obj["inactive_until"] = 0.0
                obj["spread_until"] = 0.0
                changed = True
                self.log(f"The {db_set.title()} Dragon Balls have scattered across the world and can be found again!")
        if changed:
            self.save_state()
            self.push_client_state()
        return changed

    def save_state(self):
        if not self.has_created_char or not self.state["characters"]:
            return
        self.state["active_idx"] = self.active_idx
        if self.net_role == "client":
            local_state=dict(self.state)
            roster=json.loads(json.dumps(getattr(self,"_local_roster_backup",[self.char()])))
            uid=self.state.get("player_uid")
            active_copy=json.loads(json.dumps(self.char()))
            active_copy["player_uid"]=uid
            local_idx=next((i for i,x in enumerate(roster) if x.get("player_uid")==uid or x.get("name")==active_copy.get("name")),None)
            if local_idx is None:
                roster.append(active_copy); local_idx=len(roster)-1
            else: roster[local_idx]=active_copy
            local_state["characters"]=roster
            local_state["active_idx"]=local_idx
            local_state["player_uid"]=uid
            with open(SAVE_FILE,"w",encoding="utf-8") as f: json.dump(local_state,f,indent=2)
        else:
            with open(SAVE_FILE, "w", encoding="utf-8") as f:
                json.dump(self.state, f, indent=2)
            if self.net_role == "host": self.broadcast_state_to_clients()

    def set_main_ui_visible(self, visible):
        if visible:
            self.welcome_gate.pack_forget()
            self.game_shell.pack(fill=tk.BOTH, expand=True)
        else:
            self.game_shell.pack_forget()
            self.welcome_gate.pack(fill=tk.BOTH, expand=True)

    def return_to_main_menu(self):
        if self.net_role in ("host", "client"):
            if not messagebox.askyesno("Leave Multiplayer", "Disconnect from the multiplayer session and return to the main menu?"):
                return
            self.disconnect_from_server(show_menu=True)
        else:
            self.show_main_menu()

    def disconnect_from_server(self, show_menu=False):
        if self.net_role == "client":
            sock=self.net_sock
            try:
                if sock: self._net_send(sock,{"type":"disconnect"})
            except Exception: pass
            self.net_role="solo"
            try:
                if sock: sock.shutdown(socket.SHUT_RDWR); sock.close()
            except Exception: pass
            self._client_disconnect_cleanup()
        elif self.net_role == "host":
            if self.active_battle: self._sync_combatants_back_to_chars()
            self._broadcast_packet({"type":"server_shutdown","message":"The host has closed the session."})
            with self.net_lock:
                clients=list(self.net_clients)
            for conn in clients:
                try: conn.shutdown(socket.SHUT_RDWR); conn.close()
                except Exception: pass
            srv=self.net_sock
            self.net_role="solo"; self.net_session_id="local"; self.net_sock=None
            try:
                if srv: srv.close()
            except Exception: pass
            self.net_clients=[]; self.net_conn_sessions={}; self.net_conn_challenges={}
            self.net_players={}; self.net_parties={}; self.net_pending_challenges={}; self.net_pending_invites={}
            self.party_members=[]; self.online_player_count=1; self.active_battle=None
            self.net_ssl_context=None; self.net_password=""
            if self.active_combat_win:
                try: self.active_combat_win.destroy()
                except Exception: pass
                self.active_combat_win=None
            for ch in self.state.get("characters",[]):
                ch["owner_session_id"]="host" if ch.get("player_uid")==self.state.get("player_uid") else f"offline:{ch.get('player_uid')}"
                ch.pop("online",None)
            self.save_state(); self.refresh_all()
        if show_menu: self.show_main_menu()

    def show_main_menu(self):
        self.game_shell.pack_forget()
        self.welcome_gate.pack_forget()
        self.main_menu.pack(fill=tk.BOTH, expand=True)
        count = len(self.local_character_indices())
        self.menu_status_lbl.config(text=f"{count}/{MAX_CHARS} fighter slots used. Character selection happens after choosing a game mode.")

    def open_ascii_world_branch(self):
        """Launch the isolated ASCII-world prototype; stable navigation remains unchanged."""
        win = tk.Toplevel(self.root)
        ASCIIWorldBranch(win, self)

    def open_roster_manager(self):
        win = tk.Toplevel(self.root)
        win.title("Character Roster")
        win.geometry("620x470")
        win.configure(bg="#0c101a")
        ttk.Label(win, text="CHARACTER ROSTER", font=("Segoe UI", 16, "bold"), foreground="#fbbf24", padding=12).pack(anchor=tk.W)
        tree = ttk.Treeview(win, columns=("race", "level", "status"), show="tree headings", height=12)
        tree.heading("#0", text="Fighter")
        tree.heading("race", text="Race")
        tree.heading("level", text="Level")
        tree.heading("status", text="Status")
        tree.column("#0", width=210)
        tree.column("race", width=150)
        tree.column("level", width=70, anchor=tk.CENTER)
        tree.column("status", width=110, anchor=tk.CENTER)
        tree.pack(fill=tk.BOTH, expand=True, padx=12, pady=8)
        local_indices=self.local_character_indices()
        for i in local_indices:
            ch=self.state["characters"][i]
            tree.insert("", tk.END, iid=str(i), text=ch.get("name", "Fighter"), values=(ch.get("race", "Unknown"), ch.get("level", 1), "Alive" if ch.get("alive", True) else "Deceased"))
        row = ttk.Frame(win, padding=12)
        row.pack(fill=tk.X)
        def create_new():
            if len(self.local_character_indices()) >= MAX_CHARS:
                messagebox.showwarning("Roster Full", f"Maximum {MAX_CHARS} characters allowed.", parent=win)
                return
            win.destroy()
            self.create_char_dialog(must_create=not self.local_character_indices())
        def switch_selected():
            sel = tree.selection()
            if not sel:
                messagebox.showinfo("Select Fighter", "Choose a fighter from the roster.", parent=win)
                return
            self.active_idx = int(sel[0])
            self.state["active_idx"] = self.active_idx
            self.has_created_char = True
            self.save_state()
            win.destroy()
            self.show_main_menu()
        ttk.Button(row, text="Create New Fighter", style="Accent.TButton", command=create_new).pack(side=tk.LEFT, padx=4)
        ttk.Button(row, text="Switch / Select", command=switch_selected).pack(side=tk.LEFT, padx=4)
        ttk.Button(row, text="Close", command=win.destroy).pack(side=tk.RIGHT, padx=4)

    def open_character_select(self, mode):
        local_indices=self.local_character_indices()
        if not local_indices:
            messagebox.showinfo("Create a Fighter", "Create your first fighter from Character Roster before entering the game.")
            self.open_roster_manager()
            return
        win = tk.Toplevel(self.root)
        win.title("Select Fighter")
        win.geometry("560x390")
        win.configure(bg="#0c101a")
        mode_label = {"solo": "SOLO ADVENTURE", "host": "HOST MULTIPLAYER", "join": "JOIN MULTIPLAYER"}.get(mode, "SELECT FIGHTER")
        ttk.Label(win, text=mode_label, font=("Segoe UI", 16, "bold"), foreground="#fbbf24", padding=12).pack(anchor=tk.W)
        ttk.Label(win, text="Choose the character to load into this session.", padding=(12, 0)).pack(anchor=tk.W)
        tree = ttk.Treeview(win, columns=("race", "level", "status"), show="tree headings", height=9)
        for col, label, width in (("#0", "Character", 190), ("race", "Race", 140), ("level", "Level", 65), ("status", "Status", 90)):
            tree.heading(col, text=label); tree.column(col, width=width)
        tree.pack(fill=tk.BOTH, expand=True, padx=12, pady=10)
        for i in local_indices:
            ch=self.state["characters"][i]
            tree.insert("", tk.END, iid=str(i), text=ch.get("name", "Fighter"), values=(ch.get("race", "Unknown"), ch.get("level", 1), "Alive" if ch.get("alive", True) else "Deceased"))
        selected=self.active_idx if self.active_idx in local_indices else local_indices[0]
        tree.selection_set(str(selected))
        def enter():
            sel = tree.selection()
            if not sel: return
            self.active_idx = int(sel[0]); self.state["active_idx"] = self.active_idx
            self.has_created_char = True
            self.main_menu.pack_forget()
            self.set_main_ui_visible(True)
            self.refresh_all()
            win.destroy()
            if mode == "host": self.host_game_dialog()
            elif mode == "join": self.join_game_dialog()
            else:
                self.net_role = "solo"
                self.online_player_count = 1
                self.refresh_all()
        ttk.Button(win, text="Enter World", style="Accent.TButton", command=enter).pack(pady=(0, 12))

    def force_initial_character_creation(self):
        if self.has_created_char:
            return
        self.create_char_dialog(must_create=True)

    def char(self):
        return self.state["characters"][self.active_idx]

    def local_character_indices(self):
        uid=self.state.get("player_uid")
        return [i for i,ch in enumerate(self.state.get("characters",[])) if ch.get("player_uid",uid)==uid]

    def can_act(self, show_msg=True):
        if not self.has_created_char or not self.state["characters"]:
            return False
        now = time.time()
        c = self.char()
        if now < c.get("travel_until", 0.0):
            rem = int(math.ceil(c["travel_until"] - now))
            if show_msg:
                messagebox.showinfo(
                    "In Hyperspace Transit",
                    f"Your spaceship is flying to {c.get('travel_dest_planet')}! You cannot act until it lands in {rem}s."
                )
            return False
        if now < self.blackout_until:
            rem = int(math.ceil(self.blackout_until - now))
            if show_msg:
                messagebox.showwarning("Passed Out", f"You passed out from exhaustion! Unable to act for {rem}s.")
            return False
        if self.is_resting:
            if show_msg:
                messagebox.showinfo("Resting", "You are currently resting! Click 'Stop Resting' to act again.")
            return False
        return True

    def log(self, text):
        if not self.has_created_char:
            return
        stamp = time.strftime("%H:%M:%S")
        self.feed.configure(state=tk.NORMAL)
        self.feed.insert(tk.END, f"[{stamp}] {text}\n")
        self.feed.see(tk.END)
        self.feed.configure(state=tk.DISABLED)

    def post_chat(self, sender, text, channel="OOC", planet="", area="", sub_area=None):
        if self.net_role == "client":
            self._net_send(self.net_sock,{"type":"chat","message":str(text)[:500],"channel":channel,"planet":planet,"area":area,"sub_area":sub_area})
            return
        stamp = time.strftime("%H:%M:%S")
        entry = {
            "ts": stamp,
            "sender": sender,
            "text": text,
            "channel": channel,
            "planet": planet,
            "area": area,
            "sub_area": sub_area,
        }
        self.state.setdefault("chat_messages", []).append(entry)
        self.state["chat_messages"] = self.state["chat_messages"][-200:]
        self._render_chat_log()
        if self.net_role == "host":
            self._broadcast_packet({"type":"chat","entry":entry})

    def _can_hear_chat(self, msg_obj):
        if isinstance(msg_obj, str):
            return True
        ch_type = msg_obj.get("channel", "OOC")
        if ch_type == "OOC" or not self.has_created_char:
            return True
        viewer = self.char()
        if ch_type in ("Say", "Emote"):
            return (
                viewer["planet"] == msg_obj.get("planet")
                and viewer["area"] == msg_obj.get("area")
                and viewer.get("sub_area") == msg_obj.get("sub_area")
            )
        if ch_type == "Shout":
            return (
                viewer["planet"] == msg_obj.get("planet")
                and viewer["area"] == msg_obj.get("area")
            )
        return True

    def _format_chat_line(self, msg_obj):
        if isinstance(msg_obj, str):
            return msg_obj
        stamp = msg_obj.get("ts", "")
        sender = msg_obj.get("sender", "System")
        text = msg_obj.get("text", "")
        ch = msg_obj.get("channel", "OOC")
        if ch == "Emote":
            return f"[{stamp}] [Emote | Sub-Area] * {sender} {text} *"
        return f"[{stamp}] [{ch}] {sender}: {text}"

    def _render_chat_log(self):
        if not hasattr(self, "chat_box"):
            return
        self.chat_box.configure(state=tk.NORMAL)
        self.chat_box.delete("1.0", tk.END)
        for m in self.state.get("chat_messages", []):
            if self._can_hear_chat(m):
                self.chat_box.insert(tk.END, self._format_chat_line(m) + "\n")
        self.chat_box.see(tk.END)
        self.chat_box.configure(state=tk.DISABLED)

    def send_chat_msg(self, _evt=None):
        if not self.has_created_char:
            return
        msg = self.chat_entry.get().strip()
        if not msg:
            return
        self.chat_entry.delete(0, tk.END)
        c = self.char()
        mode = self.chat_mode_cb.get() or "Say"
        self.post_chat(
            c["name"],
            msg,
            channel=mode,
            planet=c["planet"],
            area=c["area"],
            sub_area=c.get("sub_area"),
        )
        if mode in ("Say", "Shout") and random.random() < 0.18:
            npcs = self.get_area_npcs(c["planet"], c["area"], c.get("sub_area"))
            friendly = [n for n in npcs if not NPCS_DB.get(n, {}).get("hostile")]
            if friendly:
                speaker = random.choice(friendly)
                self.post_chat(
                    speaker,
                    NPCS_DB[speaker].get("greeting", "Stay sharp out there!"),
                    channel="Say",
                    planet=c["planet"],
                    area=c["area"],
                    sub_area=c.get("sub_area"),
                )
        self.save_state()
        self.push_client_state()

    def host_game_dialog(self):
        if not self.has_created_char:
            return
        port_s = simpledialog.askstring("Host Multiplayer", f"Enter host port [default {DEFAULT_PORT}]:")
        port = DEFAULT_PORT
        if port_s and port_s.strip().isdigit():
            port = int(port_s.strip())
        if not 1 <= port <= 65535:
            messagebox.showerror("Invalid Port", "Choose a TCP port between 1 and 65535.")
            return
        password = simpledialog.askstring("Server Access Password", "Set a password players must enter to join:", show="*")
        if not password or len(password) < 6:
            messagebox.showwarning("Password Required", "Choose a server password of at least 6 characters.")
            return
        self.net_password = password
        self.net_ssl_context = None
        if messagebox.askyesno("TLS Encryption", "Enable TLS encryption? Recommended for internet hosting. You need a trusted TLS certificate and private key."):
            cert_path = filedialog.askopenfilename(title="Select TLS Certificate", filetypes=[("PEM certificate", "*.pem *.crt"), ("All files", "*.*")])
            key_path = filedialog.askopenfilename(title="Select TLS Private Key", filetypes=[("PEM private key", "*.pem *.key"), ("All files", "*.*")])
            if not cert_path or not key_path: return
            try:
                ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                ctx.load_cert_chain(certfile=cert_path, keyfile=key_path)
                self.net_ssl_context = ctx
            except Exception as exc:
                messagebox.showerror("TLS Setup Failed", str(exc)); return
        else:
            messagebox.showwarning("Unencrypted Connection", "Connections will not be encrypted. Use this only on a trusted LAN. For internet play, enable TLS with a trusted certificate.")
        try:
            srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind(("0.0.0.0", port))
            srv.listen(128)
            srv.settimeout(1.0)
        except Exception as exc:
            messagebox.showerror("Host Error", f"Could not bind port {port}: {exc}")
            return
        self.net_role = "host"
        self.net_session_id = "host"
        self.net_sock = srv
        self.net_players = {"host": {"session_id": "host", "name": self.char()["name"], "character_name": self.char()["name"], "connected": True, "player_uid": self.state.get("player_uid")}}
        self.char()["owner_session_id"] = "host"
        self.char()["player_uid"] = self.state.get("player_uid")
        threading.Thread(target=self._host_accept_loop, args=(srv,), daemon=True).start()
        self.log(f"Hosting multiplayer game on TCP port {port}. For internet play, forward TCP {port} on your router to this PC and share your public IP/hostname.")
        messagebox.showinfo("Internet Hosting", f"Server listening on port {port}.\n\nFor players outside your home network:\n1. Allow this game through Windows Firewall.\n2. Forward TCP port {port} on your router to this PC's local IP.\n3. Give players your public IP/hostname and port.\n\nYour router/ISP must allow inbound connections; CGNAT may require a VPS or tunnel. Use TLS for internet connections.")
        self.refresh_all()
        self.broadcast_state_to_clients()

    def _host_accept_loop(self, srv):
        while self.net_role == "host":
            try:
                conn, addr = srv.accept()
                conn.settimeout(30.0)
                if self.net_ssl_context:
                    try:
                        conn = self.net_ssl_context.wrap_socket(conn, server_side=True)
                    except Exception:
                        try: conn.close()
                        except Exception: pass
                        continue
                nonce = uuid.uuid4().hex
                self.net_conn_challenges[conn] = nonce
                self._net_send(conn, {"type":"challenge", "nonce":nonce})
                with self.net_lock:
                    self.net_clients.append(conn)
                    self.online_player_count = 1 + len(self.net_clients)
                threading.Thread(target=self._host_client_worker, args=(conn, addr), daemon=True).start()
                self.root.after(0, lambda a=addr: self.log(f"Incoming connection from {a[0]}:{a[1]} — awaiting player handshake."))
            except socket.timeout:
                continue
            except Exception:
                break

    def _net_send(self, sock, packet):
        try:
            payload = (json.dumps(packet, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")
            with self.net_send_lock:
                sock.sendall(payload)
            return True
        except Exception:
            return False

    def _host_client_worker(self, conn, addr):
        buf = ""
        session_id = None
        try:
            while self.net_role == "host":
                data = conn.recv(65536)
                if not data:
                    break
                buf += data.decode("utf-8", errors="strict")
                if len(buf) > 8_000_000:
                    break
                while "\n" in buf:
                    line, buf = buf.split("\n", 1)
                    if not line.strip():
                        continue
                    pkt = json.loads(line)
                    if session_id is None:
                        if pkt.get("type") != "hello" or not isinstance(pkt.get("character"), dict):
                            raise ValueError("First packet must be a valid hello handshake")
                        nonce = self.net_conn_challenges.get(conn, "")
                        expected = hmac.new(self.net_password.encode("utf-8"), nonce.encode("utf-8"), hashlib.sha256).hexdigest()
                        if not nonce or not hmac.compare_digest(expected, str(pkt.get("proof", ""))):
                            self._net_send(conn, {"type":"error", "message":"Invalid server password."})
                            break
                        conn.settimeout(None)
                        session_id = uuid.uuid4().hex
                        self.net_conn_sessions[conn] = session_id
                        self.root.after(0, lambda sid=session_id, packet=pkt, c=conn: self._host_register_client(c, sid, packet))
                    else:
                        self.root.after(0, lambda sid=session_id, packet=pkt: self._host_handle_packet(sid, packet))
        except Exception as exc:
            self.root.after(0, lambda e=str(exc): self.log(f"Network client ended: {e}"))
        finally:
            try: conn.close()
            except Exception: pass
            with self.net_lock:
                if conn in self.net_clients: self.net_clients.remove(conn)
                sid = self.net_conn_sessions.pop(conn, None)
                self.net_conn_challenges.pop(conn, None)
                self.online_player_count = 1 + len(self.net_clients)
            if sid:
                self.root.after(0, lambda sid=sid, a=addr: self._host_client_disconnected(sid, a))

    def _host_register_client(self, conn, session_id, packet):
        if conn not in self.net_clients: return
        ch = packet.get("character", {})
        if not isinstance(ch, dict) or not ch.get("name") or not ch.get("race"):
            self._net_send(conn, {"type": "error", "message": "Invalid character data."})
            return
        # Each network session owns one character. Never accept a client-supplied world/save replacement.
        clean = json.loads(json.dumps(ch))
        player_uid = str(packet.get("player_uid") or uuid.uuid4().hex)[:64]
        clean["player_uid"] = player_uid
        clean.setdefault("character_uid", uuid.uuid4().hex)
        clean["owner_session_id"] = session_id
        clean["online"] = True
        ensure_char_defaults(clean)
        existing = next((x for x in self.state["characters"] if x.get("character_uid") == clean.get("character_uid") and x.get("player_uid") == player_uid), None)
        if existing is None:
            collision = next((x for x in self.state["characters"] if x["name"].casefold() == clean["name"].casefold()), None)
            if collision:
                clean["name"] = f"{clean['name']} [{session_id[:4]}]"
            self.state["characters"].append(clean)
        else:
            clean["name"] = existing["name"]
            self.state["characters"][self.state["characters"].index(existing)] = clean
        self.net_players[session_id] = {"session_id": session_id, "player_uid": player_uid, "name": clean["name"], "character_name": clean["name"], "connected": True}
        self._net_send(conn, {"type": "welcome", "session_id": session_id, "character_name": clean["name"]})
        self.log(f"{clean['name']} joined the server.")
        self.save_state()
        self.broadcast_state_to_clients()
        self.refresh_all()

    def _host_client_disconnected(self, session_id, addr):
        player=self.net_players.pop(session_id,None)
        for ch in self.state.get("characters",[]):
            if ch.get("owner_session_id")==session_id: ch["online"]=False
        self.net_parties.pop(session_id,None)
        for party in self.net_parties.values():
            party["members"]=[x for x in party.get("members",[]) if x!=session_id]
        self._sync_party_names()
        self.log(f"Player {player.get('name',session_id[:6]) if player else session_id[:6]} disconnected ({addr[0]}).")
        # Keep their last saved character in the world, but mark it offline.
        if self.active_battle:
            for cmb in self.active_battle.get("combatants", []):
                if cmb.get("owner_session_id") == session_id:
                    cmb["disconnected"] = True
                    cmb["is_user_controlled"] = False
            pending=self.active_battle.get("remote_defense_pending")
            if pending and pending.get("session_id")==session_id:
                self.active_battle.pop("remote_defense_pending",None)
            current=self._get_current_turn_combatant()
            if current and current.get("owner_session_id")==session_id:
                self._advance_to_next_valid_turn()
            self._refresh_combat_window()
        self.save_state(); self.broadcast_state_to_clients(); self.refresh_all()

    def _host_handle_packet(self, session_id, pkt):
        if session_id not in self.net_players: return
        ptype = pkt.get("type")
        if ptype == "character_update":
            incoming = pkt.get("character")
            if not isinstance(incoming, dict): return
            current = next((x for x in self.state["characters"] if x.get("owner_session_id") == session_id), None)
            if current is None: return
            safe = json.loads(json.dumps(incoming))
            if safe.get("race") not in RACES or not isinstance(safe.get("stats"),dict): return
            for stat in ("str","vit","ki","spd"):
                try: safe["stats"][stat]=max(0,min(1000000,int(float(safe["stats"].get(stat,25)))))
                except Exception: return
            try:
                safe["level"]=max(1,min(10000,int(safe.get("level",1))))
                safe["xp"]=max(0,min(10**15,int(safe.get("xp",0))))
                safe["zeni"]=max(0,min(10**12,int(safe.get("zeni",0))))
                safe["hp"]=max(0,int(safe.get("hp",1)))
                safe["ki_pool"]=max(0,int(safe.get("ki_pool",1)))
                safe["stamina_pool"]=max(0,int(safe.get("stamina_pool",1)))
            except Exception: return
            if not isinstance(safe.get("inventory",{}),dict): safe["inventory"]={}
            safe["inventory"]={str(k):max(0,min(10**9,int(v))) for k,v in safe["inventory"].items() if str(k) in ITEMS_DB and str(v).lstrip("-").isdigit()}
            safe["skills"]=[sk for sk in safe.get("skills",[]) if sk in SKILLS_DB] if isinstance(safe.get("skills",[]),list) else ["Punch","Kick"]
            safe["owner_session_id"] = session_id
            safe["player_uid"] = current.get("player_uid")
            safe["character_uid"] = current.get("character_uid")
            safe["name"] = current["name"]
            ensure_char_defaults(safe)
            self.state["characters"][self.state["characters"].index(current)] = safe
            # Keep the live combatant linked to the canonical server-owned character.
            if self.active_battle:
                for cmb in self.active_battle["combatants"]:
                    if cmb.get("owner_session_id") == session_id:
                        cmb["char_ref"] = safe
            self.save_state(); self.broadcast_state_to_clients(); self.refresh_all()
        elif ptype == "drop_inventory_item":
            ch = next((x for x in self.state.get("characters",[]) if x.get("owner_session_id") == session_id and x.get("alive",True)), None)
            key = str(pkt.get("item_key", "")); qty = max(1, min(999, int(pkt.get("quantity",1))))
            if not ch or key not in ITEMS_DB or int(ch.get("inventory",{}).get(key,0)) < qty: return
            for slot, equipped_key in list(ch.get("equipped",{}).items()):
                if equipped_key == key: ch["equipped"][slot] = None
            ch["inventory"][key] -= qty
            if ch["inventory"][key] <= 0: ch["inventory"].pop(key,None)
            _drop = {"id":uuid.uuid4().hex,"item_key":key,"quantity":qty,"planet":ch["planet"],"area":ch["area"],"sub_area":ch.get("sub_area"),"dropped_by":ch["name"]}
            if ITEMS_DB[key].get("category") == "armor": _drop["durability"] = ch.setdefault("armor_durability",{}).get(key,ITEMS_DB[key].get("durability",100))
            elif ITEMS_DB[key].get("category") == "underwear": _drop["durability"] = ch.setdefault("underwear_durability",{}).get(key,100)
            self.state.setdefault("dropped_items",[]).append(_drop)
            self.save_state(); self.broadcast_state_to_clients(); self.refresh_all()
        elif ptype == "pickup_ground_item":
            drop_id = str(pkt.get("drop_id", ""))[:80]
            ch = next((x for x in self.state.get("characters", []) if x.get("owner_session_id") == session_id and x.get("alive", True)), None)
            drop = next((x for x in self.state.setdefault("dropped_items", []) if x.get("id") == drop_id), None)
            if not ch or not drop or drop.get("planet") != ch.get("planet") or drop.get("area") != ch.get("area") or drop.get("sub_area") != ch.get("sub_area"):
                return
            key = drop.get("item_key")
            if key not in ITEMS_DB: return
            ch.setdefault("inventory", {})[key] = ch["inventory"].get(key, 0) + int(drop.get("quantity", 1))
            if "durability" in drop:
                if ITEMS_DB[key].get("category") == "armor": ch.setdefault("armor_durability",{})[key] = int(drop["durability"])
                elif ITEMS_DB[key].get("category") == "underwear": ch.setdefault("underwear_durability",{})[key] = int(drop["durability"])
            self.state["dropped_items"].remove(drop)
            self.save_state(); self.broadcast_state_to_clients(); self.refresh_all()
        elif ptype == "claim_korin_senzu":
            ch = next((x for x in self.state.get("characters", []) if x.get("owner_session_id") == session_id and x.get("alive", True)), None)
            if not ch or ch.get("planet") != "Earth" or ch.get("area") != "Korin Tower":
                return
            self._update_korin_senzu_growth(time.time())
            stock = max(0, min(5, int(self.state.get("korin_senzu_stock", 0))))
            if stock <= 0:
                self._send_to_session(session_id, {"type":"server_message", "message":"Korin’s crop has no Senzu Beans ready yet."})
                return
            ch.setdefault("inventory", {})["senzu_bean"] = int(ch.get("inventory", {}).get("senzu_bean", 0)) + 1
            self.state["korin_senzu_stock"] = stock - 1
            self.log(f"{ch['name']} claimed a Senzu Bean from Korin’s crop. {stock - 1}/5 remain.")
            self.save_state(); self.broadcast_state_to_clients(); self.refresh_all()
        elif ptype == "pickup_ground_dragonball":
            drop_id = str(pkt.get("drop_id", ""))[:80]
            ch = next((x for x in self.state.get("characters", []) if x.get("owner_session_id") == session_id and x.get("alive", True)), None)
            drop = next((x for x in self.state.setdefault("dropped_items", []) if x.get("id") == drop_id), None)
            if not ch or not drop or drop.get("planet") != ch.get("planet") or drop.get("area") != ch.get("area") or drop.get("sub_area") != ch.get("sub_area"):
                return
            key = drop.get("item_key")
            if key not in ITEMS_DB or ITEMS_DB[key].get("category") != "dragonball":
                return
            ch.setdefault("inventory", {})[key] = ch["inventory"].get(key, 0) + 1
            self.state["dropped_items"].remove(drop)
            self.log(f"{ch['name']} recovered {ITEMS_DB[key]['name']} from the ground.")
            self.save_state(); self.broadcast_state_to_clients(); self.refresh_all()
        elif ptype == "world_update":
            patch=pkt.get("world",{})
            if not isinstance(patch,dict): return
            merge_keys=("world_damage","planet_destroyed","dead_npcs","dropped_items","apartments_owned","apartments_locked","houses_owned","mansions_owned")
            for key in merge_keys:
                value=patch.get(key)
                if isinstance(value,dict): self.state.setdefault(key,{}).update(value)
            db=patch.get("dragonballs")
            if isinstance(db,dict):
                target=self.state.setdefault("dragonballs",{})
                for set_name in ("earth","namek"):
                    if isinstance(db.get(set_name),dict): target[set_name]=db[set_name]
            if isinstance(patch.get("budokai_champion"),str): self.state["budokai_champion"]=patch["budokai_champion"][:100]
            if isinstance(patch.get("last_invasion_slot"),int): self.state["last_invasion_slot"]=patch["last_invasion_slot"]
            if patch.get("invasion_boss") is None or isinstance(patch.get("invasion_boss"),dict): self.state["invasion_boss"]=patch.get("invasion_boss")
            self.save_state(); self.broadcast_state_to_clients(); self.refresh_all()
        elif ptype == "start_battle":
            if self.active_battle:
                self._send_to_session(session_id,{"type":"notice","message":"A battle is already underway. Join the active battle from the Area Entities list."})
                return
            raw_spec = pkt.get("enemies") or []
            if not isinstance(raw_spec, list): return
            spec=[]
            for raw_enemy in raw_spec[:25]:
                if not isinstance(raw_enemy,dict): continue
                name=str(raw_enemy.get("name",""))[:100].strip()
                if not name: continue
                try: enemy_pl=max(1,min(10**12,int(float(raw_enemy.get("pl",1)))))
                except Exception: continue
                item={"name":name,"pl":enemy_pl}
                for key in ("is_npc","is_monster","is_saga","is_invasion"):
                    if key in raw_enemy: item[key]=bool(raw_enemy[key])
                for key in ("reward_zeni","xp"):
                    if key in raw_enemy:
                        try: item[key]=max(0,min(10**9,int(raw_enemy[key])))
                        except Exception: item[key]=0
                for key in ("drop_item","saga_id","saga_stage_id"):
                    if isinstance(raw_enemy.get(key),str): item[key]=raw_enemy[key][:100]
                spec.append(item)
            if not spec:
                self._send_to_session(session_id,{"type":"notice","message":"The requested encounter did not contain any valid enemies."})
                return
            player = next((x for x in self.state["characters"] if x.get("owner_session_id") == session_id), None)
            if not player or not player.get("alive", True): return
            previous_idx = self.active_idx
            self.active_idx = self.state["characters"].index(player)
            self._battle_requester_session = session_id
            self.start_combat(spec, lethal=bool(pkt.get("lethal", True)))
            self._battle_requester_session = None
            self.active_idx = min(previous_idx, len(self.state["characters"]) - 1)
            self.refresh_all()
        elif ptype == "join_battle":
            if not self.active_battle:
                self._send_to_session(session_id,{"type":"notice","message":"There is no active battle to join."})
                return
            player = next((x for x in self.state["characters"] if x.get("owner_session_id") == session_id), None)
            if player and player.get("alive", True) and player.get("planet") == self.active_battle.get("planet") and player.get("area") == self.active_battle.get("area"):
                side = pkt.get("side", "team_a")
                if side == "ffa": side = f"ffa_{session_id}"
                if side not in ("team_a", "team_b") and not str(side).startswith("ffa_"): side = "team_a"
                self._add_network_combatant(player, session_id, side)
                party = next((p for leader,p in self.net_parties.items() if leader == session_id or session_id in p.get("members", [])), None)
                if party:
                    party_ids=list(party.get("members", []))+([party.get("leader")] if party.get("leader") != session_id else [])
                    for member_sid in party_ids:
                        member_name=self.net_players.get(member_sid,{}).get("character_name")
                        member=next((x for x in self.state["characters"] if x.get("owner_session_id")==member_sid and x.get("alive",True) and (not member_name or x.get("name")==member_name)),None)
                        if member and member.get("planet")==self.active_battle.get("planet") and member.get("area")==self.active_battle.get("area"):
                            self._add_network_combatant(member,member_sid,side)
        elif ptype == "battle_action":
            b = self.active_battle
            cur = self._get_current_turn_combatant() if b else None
            if cur and cur.get("owner_session_id") == session_id and pkt.get("battle_id") == b.get("battle_id"):
                self._remote_action_authorized_session = session_id
                try: self.player_use_combat_skill(str(pkt.get("skill", "")), str(pkt.get("target_id", "")))
                finally: self._remote_action_authorized_session = None
        elif ptype == "battle_end_turn":
            b = self.active_battle
            cur = self._get_current_turn_combatant() if b else None
            if cur and cur.get("owner_session_id") == session_id and pkt.get("battle_id") == b.get("battle_id"):
                self._remote_action_authorized_session = session_id
                try: self.player_end_combat_turn()
                finally: self._remote_action_authorized_session = None
        elif ptype == "battle_flee":
            b = self.active_battle
            cur = self._get_current_turn_combatant() if b else None
            if cur and cur.get("owner_session_id") == session_id and pkt.get("battle_id") == b.get("battle_id"):
                self._remote_action_authorized_session = session_id
                try: self.player_flee_combat()
                finally: self._remote_action_authorized_session = None
        elif ptype == "defense_response":
            self._host_apply_remote_defense(session_id, pkt)
        elif ptype == "party_invite":
            target = str(pkt.get("target_session_id", ""))
            if target == "host":
                accepted = messagebox.askyesno("Party Invitation", f"{self.net_players.get(session_id,{}).get('name','A player')} invited you to their party. Accept?")
                if accepted:
                    leader=next((lead for lead,party in self.net_parties.items() if lead==session_id or session_id in party.get("members",[])),session_id)
                    party=self.net_parties.setdefault(leader,{"leader":leader,"members":[]})
                    if "host" not in party["members"]: party["members"].append("host")
                    self._sync_party_names(); self.broadcast_state_to_clients(); self.refresh_all()
                else:
                    self._send_to_session(session_id,{"type":"notice","message":"Your party invitation was declined."})
            elif target in self.net_players:
                leader = next((lead for lead,party in self.net_parties.items() if lead == session_id or session_id in party.get("members", [])), session_id)
                invite_id = uuid.uuid4().hex
                self.net_pending_invites[invite_id] = {"from": session_id, "leader": leader, "to": target}
                self._send_to_session(target, {"type": "party_invite", "invite_id": invite_id, "from_name": self.net_players[session_id]["name"]})
        elif ptype == "party_response":
            invite = self.net_pending_invites.pop(str(pkt.get("invite_id", "")), None)
            if invite and invite["to"] == session_id and pkt.get("accepted"):
                leader=invite.get("leader",invite["from"])
                party = self.net_parties.setdefault(leader, {"leader": leader, "members": []})
                if session_id not in party["members"]: party["members"].append(session_id)
                self._sync_party_names(); self.broadcast_state_to_clients(); self.refresh_all()
            elif invite and invite["to"] == session_id:
                self._send_to_session(invite["from"],{"type":"notice","message":"Your party invitation was declined."})
        elif ptype == "party_kick":
            target=str(pkt.get("target_session_id",""))
            party=self.net_parties.get(session_id)
            if party and target in party.get("members",[]):
                party["members"].remove(target); self._sync_party_names(); self.broadcast_state_to_clients(); self.refresh_all()
        elif ptype == "party_leave":
            for party in self.net_parties.values():
                if session_id in party.get("members",[]): party["members"].remove(session_id)
            self._sync_party_names(); self.broadcast_state_to_clients(); self.refresh_all()
        elif ptype == "party_disband":
            self.net_parties.pop(session_id,None)
            self._sync_party_names(); self.broadcast_state_to_clients(); self.refresh_all()
        elif ptype == "pvp_challenge":
            target = str(pkt.get("target_session_id", ""))
            if target == "host":
                accepted=messagebox.askyesno("PvP Challenge",f"{self.net_players.get(session_id,{}).get('name','A player')} challenged you to a {'fight to the death' if pkt.get('lethal') else 'friendly spar'}. Accept?")
                if accepted:
                    if self.active_battle: self._send_to_session(session_id,{"type":"notice","message":"The challenge was accepted, but the server is already managing another battle."})
                    else: self._host_start_pvp(session_id,"host",bool(pkt.get("lethal")))
                else: self._send_to_session(session_id,{"type":"notice","message":"Your PvP challenge was declined."})
            elif target in self.net_players:
                challenge_id = uuid.uuid4().hex
                self.net_pending_challenges[challenge_id] = {"from": session_id, "to": target, "lethal": bool(pkt.get("lethal"))}
                self._send_to_session(target, {"type": "pvp_challenge", "challenge_id": challenge_id, "from_name": self.net_players[session_id]["name"], "lethal": bool(pkt.get("lethal"))})
        elif ptype == "pvp_response":
            challenge = self.net_pending_challenges.pop(str(pkt.get("challenge_id", "")), None)
            if challenge and challenge["to"] == session_id and pkt.get("accepted"):
                if self.active_battle:
                    self._send_to_session(challenge["from"], {"type":"notice","message":"The challenge was accepted, but the server is already managing another battle."})
                else:
                    self._host_start_pvp(challenge["from"], challenge["to"], challenge["lethal"])
            elif challenge:
                self._send_to_session(challenge["from"], {"type": "notice", "message": "Your PvP challenge was declined."})
        elif ptype == "chat":
            msg = str(pkt.get("message", ""))[:500]
            if msg:
                ch=next((x for x in self.state.get("characters",[]) if x.get("owner_session_id")==session_id),{})
                channel=pkt.get("channel","Say")
                if channel not in ("Say","Shout","Emote","OOC"): channel="Say"
                self.post_chat(ch.get("name","Player"),msg,channel=channel,planet=str(pkt.get("planet",ch.get("planet","")))[:80],area=str(pkt.get("area",ch.get("area","")))[:100],sub_area=str(pkt.get("sub_area") or "")[:100] or None)

    def _send_to_session(self, session_id, packet):
        with self.net_lock:
            for conn, sid in list(self.net_conn_sessions.items()):
                if sid == session_id:
                    self._net_send(conn, packet)
                    return

    def _broadcast_packet(self, packet):
        with self.net_lock:
            for conn in list(self.net_clients): self._net_send(conn, packet)

    def _sync_party_names(self):
        party = next((p for leader,p in self.net_parties.items() if leader == "host" or "host" in p.get("members", [])), {"members": []})
        ids=list(party.get("members", []))+([party.get("leader")] if party.get("leader") != "host" else [])
        self.party_members=[self.net_players.get(sid,{}).get("name",sid) for sid in ids if sid!="host"]

    def _add_network_combatant(self, ch, session_id, side="team_a"):
        b = self.active_battle
        if not b: return
        existing=next((x for x in b["combatants"] if x.get("character_uid") and x.get("character_uid")==ch.get("character_uid")),None)
        if existing:
            old_id=existing["id"]
            new_id=f"player:{session_id}:{ch['name']}"
            existing.update({"owner_session_id":session_id,"id":new_id,"char_ref":ch,"is_user_controlled":True,"disconnected":False})
            b["turn_order"]=[new_id if x==old_id else x for x in b.get("turn_order",[])]
            b["combat_log"].append(f">>> {ch['name']} reconnected and resumed their place in the battle!")
        else:
            if any(x.get("owner_session_id") == session_id for x in b["combatants"]): return
            cmb = self._make_combatant_from_char(ch, side=side, is_user_controlled=True)
            cmb["owner_session_id"] = session_id
            cmb["id"] = f"player:{session_id}:{ch['name']}"
            b["combatants"].append(cmb)
            b["turn_order"].append(cmb["id"])
            b["combat_log"].append(f">>> {ch['name']} joined the ongoing battle on side [{side}]!")
        self.broadcast_state_to_clients(); self._refresh_combat_window()

    def _host_start_pvp(self, sid_a, sid_b, lethal=False):
        if self.active_battle or sid_a not in self.net_players or sid_b not in self.net_players: return
        a_name=self.net_players.get(sid_a,{}).get("character_name")
        b_name=self.net_players.get(sid_b,{}).get("character_name")
        a = next((x for x in self.state["characters"] if x.get("owner_session_id") == sid_a and (not a_name or x.get("name")==a_name)), None)
        bch = next((x for x in self.state["characters"] if x.get("owner_session_id") == sid_b and (not b_name or x.get("name")==b_name)), None)
        if not a or not bch: return
        ca = self._make_combatant_from_char(a, side="team_a", is_user_controlled=True)
        cb = self._make_combatant_from_char(bch, side="team_b", is_user_controlled=True)
        ca["owner_session_id"] = sid_a; cb["owner_session_id"] = sid_b
        ca["id"] = f"player:{sid_a}:{a['name']}"; cb["id"] = f"player:{sid_b}:{bch['name']}"
        title = f"{a['name']} vs {bch['name']} ({'Lethal' if lethal else 'Spar'})"
        self.active_battle = {"battle_id": uuid.uuid4().hex, "initiator_session_id": sid_a, "initiator_player_uid": a.get("player_uid"), "initiator_character_uid": a.get("character_uid"), "title": title, "planet": a["planet"], "area": a["area"], "lethal": lethal, "round": 1, "combatants": [ca, cb], "turn_order": [], "turn_idx": 0, "actions_left": 3, "incoming_attacks": {}, "on_victory_cb": None, "combat_log": [f"=== ROUND 1 BEGINS: {title} ==="]}
        self._begin_combat_round(); self.open_combat_window(); self.broadcast_state_to_clients()

    def _host_apply_remote_defense(self, session_id, pkt):
        b = self.active_battle
        if not b: return
        defender = next((x for x in b["combatants"] if x.get("id") == pkt.get("defender_id") and x.get("owner_session_id") == session_id), None)
        pending = b.get("remote_defense_pending")
        if not defender or not pending or pending.get("session_id") != session_id or pending.get("attack_id") != pkt.get("attack_id"):
            return
        atk = pending["attack"]
        attacks = b.setdefault("incoming_attacks", {}).setdefault(defender["id"], [])
        if attacks: attacks.pop(0)
        attacker = next((x for x in b["combatants"] if x["id"] == atk["attacker_id"]), None)
        choice = pkt.get("choice", "take_damage")
        dmg = int(atk.get("damage", 0))
        hp_before_attack = defender.get("hp",0)
        if defender.get("char_ref"):
            defender["char_ref"]["hygiene"] = max(0.0,float(defender["char_ref"].get("hygiene",100))-0.15)
        if choice == "absorb_ki" and defender.get("race") == "Android" and SKILLS_DB.get(atk.get("skill"), {}).get("kind") in ("ki", "stun"):
            cost = 35
            if defender["stam"] >= cost:
                defender["stam"] -= cost
                attack_info = SKILLS_DB.get(atk.get("skill"), {})
                attack_cost = self._scaled_combat_cost(attacker, "ki", attack_info.get("ki_cost",0)) if attacker and attack_info.get("ki_cost",0) else 0
                restore = int(math.ceil(attack_cost * 0.50))
                defender["ki"] = min(defender["max_ki"], defender["ki"] + restore)
                b["combat_log"].append(f"[KI ABSORPTION] {defender['name']} absorbed {atk['skill']} for no damage and restored {restore:,} Ki (50% of its {attack_cost:,} Ki cost; -{cost} Stamina).")
            else:
                defender["hp"] = max(0, defender["hp"] - dmg)
                b["combat_log"].append(f"[ABSORPTION FAILED] {defender['name']} lacked the fixed 35 Stamina and took {dmg:,} damage.")
        elif choice == "dodge":
            cost = self._defense_stamina_cost(defender, dmg, 1.0) * (2 if attacker and attacker.get("keen_sight_active") else 1)
            if defender["stam"] >= cost:
                defender["stam"] -= cost; b["combat_log"].append(f"[DODGE] {defender['name']} spent {cost} Stamina and dodged {atk['skill']}!")
            else:
                defender["hp"] = max(0, defender["hp"] - dmg); b["combat_log"].append(f"[DODGE FAILED] {defender['name']} lacked {cost} Stamina and took {dmg:,} damage.")
        elif choice == "block":
            cost = self._defense_stamina_cost(defender, dmg, 0.5) * (2 if attacker and attacker.get("keen_sight_active") else 1)
            if defender["stam"] >= cost:
                defender["stam"] -= cost; reduced=max(1,dmg//2); defender["hp"]=max(0,defender["hp"]-reduced); b["combat_log"].append(f"[BLOCK] {defender['name']} spent {cost} Stamina and took {reduced:,} damage.")
            else:
                defender["hp"] = max(0, defender["hp"] - dmg); b["combat_log"].append(f"[BLOCK FAILED] {defender['name']} lacked {cost} Stamina and took {dmg:,} damage.")
        elif choice == "counter":
            sk=str(pkt.get("counter_skill",""))
            inf=SKILLS_DB.get(sk,{})
            affordable=(sk in defender.get("skills",[]) and ((inf.get("kind")=="physical" and defender["stam"]>=self._scaled_combat_cost(defender,"stam",inf.get("stam_cost",10))) or (inf.get("kind")=="ki" and defender["ki"]>=self._scaled_combat_cost(defender,"ki",inf.get("ki_cost",15)))))
            if affordable and attacker and attacker["hp"]>0:
                if inf.get("kind")=="physical":
                    defender["stam"]-=self._scaled_combat_cost(defender,"stam",inf.get("stam_cost",10)); defender["ki"]=min(defender["max_ki"],defender["ki"]+int(defender["max_ki"]*(inf.get("ki_regen",0)/200.0)))
                else: defender["ki"]-=self._scaled_combat_cost(defender,"ki",inf.get("ki_cost",15))
                counter=max(1,self._compute_technique_damage(defender,sk)); combined=dmg+counter
                secret=int(pending.get("secret_num",5)); player_pick=max(1,min(10,int(pkt.get("power_pick",5)))); enemy_pick=random.randint(1,10)
                if abs(secret-player_pick)<=abs(secret-enemy_pick):
                    attacker["hp"]=max(0,attacker["hp"]-combined)
                    b["combat_log"].append(f"[POWER STRUGGLE WON] {defender['name']} countered with {sk} and dealt {combined:,} combined damage (Secret {secret}; You {player_pick}; Opponent {enemy_pick}).")
                else:
                    defender["hp"]=max(0,defender["hp"]-combined)
                    b["combat_log"].append(f"[POWER STRUGGLE LOST] {defender['name']}'s {sk} was overpowered for {combined:,} damage (Secret {secret}; You {player_pick}; Opponent {enemy_pick}).")
            else:
                defender["hp"]=max(0,defender["hp"]-dmg); b["combat_log"].append(f"[COUNTER FAILED] {defender['name']} could not counter and took {dmg:,} damage.")
        else:
            defender["hp"]=max(0,defender["hp"]-dmg); b["combat_log"].append(f"[TAKE DAMAGE] {defender['name']} took the full {dmg:,} damage.")
        if atk.get("bio_absorb") and attacker and defender.get("hp",0) < hp_before_attack and defender.get("hp",0) < defender.get("max_hp",1)*0.10:
            self._absorb_combatant_target(attacker,defender)
        b.pop("remote_defense_pending", None)
        self._refresh_combat_window()
        if defender["hp"] <= 0:
            b["incoming_attacks"][defender["id"]] = []
            if self._check_combat_end(): return
            b["turn_idx"] += 1
            self._advance_to_next_valid_turn()
            self._refresh_combat_window()
        elif attacks:
            self._request_remote_defense(defender, attacks[0])
        else:
            self._check_combat_end(); self.broadcast_state_to_clients()

    def _request_remote_defense(self, defender, attack):
        b=self.active_battle
        if not b: return
        attack_id=uuid.uuid4().hex
        sid=defender.get("owner_session_id")
        secret_num=random.randint(1,10)
        counter_options=[]
        for sk in defender.get("skills",[]):
            inf=SKILLS_DB.get(sk,{})
            if inf.get("kind")=="physical" and defender.get("stam",0)>=self._scaled_combat_cost(defender,"stam",inf.get("stam_cost",10)): counter_options.append(sk)
            elif inf.get("kind")=="ki" and defender.get("ki",0)>=self._scaled_combat_cost(defender,"ki",inf.get("ki_cost",15)): counter_options.append(sk)
        incoming_damage = int(attack.get("damage",0))
        attacker = next((x for x in b.get("combatants", []) if x.get("id") == attack.get("attacker_id")), None)
        keen_multiplier = 2 if attacker and attacker.get("keen_sight_active") else 1
        dodge_cost = self._defense_stamina_cost(defender,incoming_damage,1.0) * keen_multiplier
        block_cost = self._defense_stamina_cost(defender,incoming_damage,0.5) * keen_multiplier
        can_absorb = defender.get("race") == "Android" and SKILLS_DB.get(attack.get("skill"),{}).get("kind") in ("ki","stun")
        b["remote_defense_pending"]={"session_id":sid,"attack_id":attack_id,"attack":attack,"secret_num":secret_num}
        self._send_to_session(sid,{"type":"defense_request","attack_id":attack_id,"defender_id":defender["id"],"attacker_name":attack.get("attacker_name","Enemy"),"skill":attack.get("skill","Attack"),"damage":incoming_damage,"dodge_cost":dodge_cost,"block_cost":block_cost,"can_absorb_ki":can_absorb,"counter_options":counter_options})
        self.broadcast_state_to_clients()

    def broadcast_state_to_clients(self):
        if self.net_role != "host": return
        battle = None
        if self.active_battle:
            battle = {k:v for k,v in self.active_battle.items() if k not in ("on_victory_cb", "remote_defense_pending")}
        payload = {"type":"state_sync", "state":self.state, "active_battle":battle, "players":list(self.net_players.values()), "parties":self.net_parties}
        self._broadcast_packet(payload)
        self.online_player_count = 1 + len(self.net_clients)

    def join_game_dialog(self):
        if not self.has_created_char: return
        target = simpledialog.askstring("Join Multiplayer", f"Enter Host IP or hostname:port (default {DEFAULT_PORT}):")
        if not target: return
        host_ip=target.strip(); port=DEFAULT_PORT
        if ":" in host_ip:
            host_ip,p_str=host_ip.rsplit(":",1)
            if p_str.isdigit(): port=int(p_str)
        password=simpledialog.askstring("Server Password", "Enter the server access password:", show="*")
        if password is None: return
        use_tls=messagebox.askyesno("TLS Connection", "Is this server configured for TLS encryption? Choose Yes if the host enabled TLS.")
        try:
            sock=socket.socket(socket.AF_INET,socket.SOCK_STREAM); sock.settimeout(10.0); sock.connect((host_ip,port))
            if use_tls:
                context=ssl.create_default_context()
                sock=context.wrap_socket(sock,server_hostname=host_ip)
            challenge_data=b""
            while b"\n" not in challenge_data and len(challenge_data)<65536:
                chunk=sock.recv(4096)
                if not chunk: raise ConnectionError("Server closed before authentication challenge.")
                challenge_data+=chunk
            challenge_line, remainder=challenge_data.split(b"\n",1)
            challenge=json.loads(challenge_line.decode("utf-8"))
            if challenge.get("type")!="challenge": raise ConnectionError("Invalid server handshake.")
            nonce=str(challenge.get("nonce",""))
            proof=hmac.new(password.encode("utf-8"),nonce.encode("utf-8"),hashlib.sha256).hexdigest()
            sock.settimeout(None)
            self.char()["player_uid"]=self.state.get("player_uid")
            self._local_roster_backup=json.loads(json.dumps(self.state.get("characters",[])))
            self._local_active_idx_backup=self.active_idx
            self.net_role="client"; self.net_session_id="pending"; self.net_sock=sock; self.online_player_count=2
            ch=json.loads(json.dumps(self.char())); ch["player_uid"]=self.state.get("player_uid")
            self._net_send(sock,{"type":"hello","character":ch,"player_uid":self.state.get("player_uid"),"proof":proof,"protocol":2})
            if remainder:
                # A server response can arrive with the challenge packet; preserve it for the receiver loop.
                self._client_initial_buffer=remainder
        except Exception as exc:
            try: sock.close()
            except Exception: pass
            messagebox.showerror("Join Error",f"Failed to connect/authenticate with {host_ip}:{port}: {exc}"); return
        threading.Thread(target=self._client_recv_loop,args=(sock,),daemon=True).start()
        self.log(f"Connected to {host_ip}:{port}; requesting a player session.")
        self.refresh_all()

    def _client_recv_loop(self,sock):
        buf=getattr(self,"_client_initial_buffer",b"").decode("utf-8",errors="ignore")
        self._client_initial_buffer=b""
        try:
            while self.net_role=="client":
                data=sock.recv(65536)
                if not data: break
                buf+=data.decode("utf-8",errors="strict")
                if len(buf)>8_000_000: raise ValueError("Server packet too large")
                while "\n" in buf:
                    line,buf=buf.split("\n",1)
                    if not line.strip(): continue
                    pkt=json.loads(line)
                    if pkt.get("type")=="welcome":
                        self.net_session_id=pkt.get("session_id","client")
                    elif pkt.get("type")=="state_sync":
                        self.root.after(0,lambda packet=pkt:self._client_apply_snapshot(packet))
                    elif pkt.get("type")=="server_message":
                        self.root.after(0,lambda packet=pkt:messagebox.showinfo("World Event",packet.get("message","The server sent a notice.")))
                    elif pkt.get("type")=="defense_request":
                        self.root.after(0,lambda packet=pkt:self._client_show_defense_request(packet))
                    elif pkt.get("type")=="party_invite":
                        self.root.after(0,lambda packet=pkt:self._client_party_invite(packet))
                    elif pkt.get("type")=="pvp_challenge":
                        self.root.after(0,lambda packet=pkt:self._client_pvp_challenge(packet))
                    elif pkt.get("type")=="notice":
                        self.root.after(0,lambda packet=pkt:messagebox.showinfo("Multiplayer",packet.get("message","")))
                    elif pkt.get("type")=="server_shutdown":
                        self.root.after(0,lambda packet=pkt:messagebox.showinfo("Multiplayer",packet.get("message","Host closed the session.")))
                        try: sock.close()
                        except Exception: pass
                        break
                    elif pkt.get("type")=="chat":
                        self.root.after(0,lambda packet=pkt:self._client_receive_chat(packet))
                    elif pkt.get("type")=="error":
                        self.root.after(0,lambda packet=pkt:messagebox.showerror("Server",packet.get("message","Connection error")))
        except Exception as exc:
            self.root.after(0,lambda e=str(exc):self.log(f"Network connection closed: {e}"))
        finally:
            if self.net_role=="client":
                self.net_role="solo"
                try: self.root.after(0,self._client_disconnect_cleanup)
                except Exception: pass

    def _client_disconnect_cleanup(self):
        self.net_role="solo"
        self.net_session_id="local"; self.net_sock=None; self.online_player_count=1
        self.net_players={}; self.net_parties={}; self.party_members=[]; self.active_battle=None
        self._local_roster_backup=None
        if self.active_combat_win:
            try: self.active_combat_win.destroy()
            except Exception: pass
            self.active_combat_win=None
        self.state=self.load_state()
        for ch in self.state.get("characters",[]):
            ensure_char_defaults(ch); ch["owner_session_id"]="host"
        self.has_created_char=bool(self.state.get("characters"))
        self.active_idx=max(0,min(int(self.state.get("active_idx",0)),len(self.state.get("characters",[]))-1)) if self.has_created_char else 0
        self.log("Disconnected from host; returned to Solo mode.")
        if self.has_created_char: self.refresh_all()

    def _client_apply_snapshot(self,pkt):
        server_state=pkt.get("state",{})
        local_name=self.char().get("name") if self.state.get("characters") else None
        local_char=next((x for x in self.state.get("characters",[]) if x.get("name")==local_name),None) if local_name else None
        local_uid=self.state.get("player_uid")
        # Host owns the world. Preserve the joining player's identity and owned character.
        self.state.update(server_state)
        if local_uid: self.state["player_uid"] = local_uid
        if local_char:
            server_copy=next((x for x in self.state.get("characters",[]) if x.get("owner_session_id")==self.net_session_id),None)
            if server_copy is None:
                self.state["characters"].append(local_char)
        self.net_players={x.get("session_id"):x for x in pkt.get("players",[]) if x.get("session_id")}
        self.net_parties=pkt.get("parties",{})
        own=next((x for x in self.state.get("characters",[]) if x.get("owner_session_id")==self.net_session_id),None)
        if own:
            self.active_idx=self.state["characters"].index(own); self.has_created_char=True
        battle=pkt.get("active_battle")
        if battle:
            for cmb in battle.get("combatants",[]):
                if cmb.get("is_player"):
                    cmb["char_ref"]=next((x for x in self.state.get("characters",[]) if x.get("name")==cmb.get("name") and x.get("owner_session_id")==cmb.get("owner_session_id")),None) or next((x for x in self.state.get("characters",[]) if x.get("name")==cmb.get("name")),None)
            self.active_battle=battle
            if self.active_combat_win and self.active_combat_win.winfo_exists(): self._refresh_combat_window()
        else:
            self.active_battle=None
            if self.active_combat_win and self.active_combat_win.winfo_exists():
                self.active_combat_win.destroy(); self.active_combat_win=None
        self.party_members=[]
        for party in self.net_parties.values():
            if self.net_session_id in party.get("members",[]) or party.get("leader")==self.net_session_id:
                ids=party.get("members",[])+([party.get("leader")] if party.get("leader")!=self.net_session_id else [])
                self.party_members=[self.net_players.get(sid,{}).get("name",sid) for sid in ids if sid!=self.net_session_id]
                break
        if self.state.get("characters"):
            self.has_created_char=True; self.set_main_ui_visible(True)
        self.online_player_count=max(1,len(self.net_players))
        self.refresh_all()
        self.save_state()
        if self.active_battle: self.open_combat_window()

    def _client_show_defense_request(self,pkt):
        if not self.active_battle: return
        self._remote_defense_pending=pkt
        if not self.active_combat_win or not self.active_combat_win.winfo_exists(): self.open_combat_window()
        self._defense_pending=True
        self.defense_prompt_lbl.config(text=f"{pkt.get('attacker_name','Enemy')} used {pkt.get('skill','Attack')} — {int(pkt.get('damage',0)):,} potential damage.")
        current = next((x for x in self.active_battle.get("combatants", []) if x.get("id") == pkt.get("defender_id")), None)
        available_stamina = int((current or {}).get("stam", 0))
        remote_costs = {"dodge": int(pkt.get("dodge_cost", 0)), "block": int(pkt.get("block_cost", 0)), "absorb_ki": 35}
        remote_labels = {"dodge": f"Dodge - {remote_costs['dodge']} Stamina", "block": f"Block - {remote_costs['block']} Stamina", "absorb_ki": "Absorb - 35 Stamina"}
        for action, btn in getattr(self, "defense_action_buttons", {}).items():
            if action in remote_costs:
                allowed = available_stamina >= remote_costs[action]
                if action == "absorb_ki": allowed = allowed and bool(pkt.get("can_absorb_ki"))
                btn.configure(text=remote_labels[action], state="normal" if allowed else "disabled")
            elif action == "counter":
                btn.configure(state="normal" if pkt.get("counter_options") else "disabled")
        self.defense_frame.pack(fill=tk.X,padx=10,pady=(2,4),before=self.combatants_frame)
        self.active_combat_win.lift(); self._refresh_combat_window()

    def _client_receive_chat(self,pkt):
        entry=pkt.get("entry")
        if not isinstance(entry,dict):
            entry={"ts":time.strftime("%H:%M:%S"),"sender":pkt.get("from","Player"),"text":pkt.get("message",""),"channel":"OOC","planet":"","area":"","sub_area":None}
        self.state.setdefault("chat_messages",[]).append(entry)
        self.state["chat_messages"]=self.state["chat_messages"][-200:]
        self._render_chat_log()

    def _client_party_invite(self,pkt):
        accepted=messagebox.askyesno("Party Invitation",f"{pkt.get('from_name','A player')} invited you to their party. Accept?")
        self._net_send(self.net_sock,{"type":"party_response","invite_id":pkt.get("invite_id"),"accepted":accepted})

    def _client_pvp_challenge(self,pkt):
        mode="fight to the death" if pkt.get("lethal") else "friendly spar"
        accepted=messagebox.askyesno("PvP Challenge",f"{pkt.get('from_name','A player')} challenged you to a {mode}. Accept?")
        self._net_send(self.net_sock,{"type":"pvp_response","challenge_id":pkt.get("challenge_id"),"accepted":accepted})

    def push_client_state(self):
        if self.net_role=="client" and self.net_sock and self.net_session_id!="pending":
            try:
                ch=json.loads(json.dumps(self.char()))
                self._net_send(self.net_sock,{"type":"character_update","character":ch})
                world_keys=("world_damage","planet_destroyed","dead_npcs","dropped_items","apartments_owned","apartments_locked","houses_owned","mansions_owned","dragonballs","budokai_champion","last_invasion_slot","invasion_boss")
                world={k:self.state.get(k) for k in world_keys if k in self.state}
                self._net_send(self.net_sock,{"type":"world_update","world":world})
            except Exception: pass

    def build_ui(self):
        self.welcome_gate = ttk.Frame(self.root, padding=40)
        self.main_menu = ttk.Frame(self.root, padding=36)
        menu_card = ttk.LabelFrame(self.main_menu, text=GAME_TITLE, padding=28)
        menu_card.pack(expand=True, ipadx=36, ipady=22)
        ttk.Label(menu_card, text="ULTIMATE JOURNEY", font=("Segoe UI", 24, "bold"), foreground="#fbbf24").pack(pady=(4, 2))
        ttk.Label(menu_card, text="Choose how you want to enter the world.", font=("Segoe UI", 11), foreground="#93c5fd").pack(pady=(0, 22))
        menu_actions = ttk.Frame(menu_card)
        menu_actions.pack(fill=tk.X)
        ttk.Button(menu_actions, text="SOLO", style="Accent.TButton", command=lambda: self.open_character_select("solo")).pack(fill=tk.X, pady=5)
        ttk.Button(menu_actions, text="HOST GAME", command=lambda: self.open_character_select("host")).pack(fill=tk.X, pady=5)
        ttk.Button(menu_actions, text="JOIN GAME", command=lambda: self.open_character_select("join")).pack(fill=tk.X, pady=5)
        ttk.Button(menu_actions, text="CHARACTER ROSTER", command=self.open_roster_manager).pack(fill=tk.X, pady=(14, 5))
        ttk.Button(menu_actions, text="ASCII WORLD (EXPERIMENTAL BRANCH)", style="Accent.TButton", command=self.open_ascii_world_branch).pack(fill=tk.X, pady=(8, 5))
        self.menu_status_lbl = ttk.Label(menu_card, text="", foreground="#94a3b8", wraplength=420, justify=tk.CENTER)
        self.menu_status_lbl.pack(pady=(12, 0))

        self.game_shell = ttk.Frame(self.root)

        top = ttk.Frame(self.game_shell, padding=6)
        top.pack(fill=tk.X)

        ttk.Button(top, text="Main Menu", command=self.return_to_main_menu).pack(side=tk.LEFT, padx=(0, 6))
        self.disconnect_btn = ttk.Button(top, text="Disconnect", command=self.disconnect_from_server, state="disabled")
        self.disconnect_btn.pack(side=tk.LEFT, padx=(0, 8))
        ttk.Label(top, text="Character:", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        self.char_combo = ttk.Combobox(top, state="readonly", width=26)
        self.char_combo.pack(side=tk.LEFT, padx=4)
        self.char_combo.state(["disabled"])

        ttk.Button(top, text="Edit Character Info", command=self.edit_char_info_dialog).pack(side=tk.LEFT, padx=2)
        ttk.Button(top, text="Save", style="Accent.TButton", command=self.save_and_notify).pack(side=tk.LEFT, padx=2)
        ttk.Button(top, text="Export JSON", command=self.export_save).pack(side=tk.LEFT, padx=2)

        self.clock_lbl = ttk.Label(top, text="", font=("Consolas", 9, "bold"), foreground="#fbbf24")
        self.clock_lbl.pack(side=tk.RIGHT, padx=6)
        self.hud_lbl = ttk.Label(top, text="", font=("Consolas", 9, "bold"), foreground="#fbbf24")
        self.hud_lbl.pack(side=tk.RIGHT, padx=6)

        vitals = ttk.Frame(self.game_shell, padding=(8, 3))
        vitals.pack(fill=tk.X)
        ttk.Label(vitals, text="XP:", foreground="#c084fc", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=(8,2))
        self.xp_hud_bar = ttk.Progressbar(vitals, length=150, maximum=100)
        self.xp_hud_bar.pack(side=tk.LEFT, padx=2)
        self.xp_hud_lbl = ttk.Label(vitals, text="0%", width=10, font=("Consolas", 8))
        self.xp_hud_lbl.pack(side=tk.LEFT, padx=(0,6))

        ttk.Label(vitals, text="HP:", foreground="#34d399", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        self.hp_hud_bar = ttk.Progressbar(vitals, length=80, maximum=100)
        self.hp_hud_bar.pack(side=tk.LEFT, padx=(2, 3))
        self.hp_hud_lbl = ttk.Label(vitals, text="100%", width=5, font=("Consolas", 8))
        self.hp_hud_lbl.pack(side=tk.LEFT, padx=(0, 6))

        ttk.Label(vitals, text="Ki:", foreground="#38bdf8", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        self.ki_hud_bar = ttk.Progressbar(vitals, length=75, maximum=100)
        self.ki_hud_bar.pack(side=tk.LEFT, padx=(2, 3))
        self.ki_hud_lbl = ttk.Label(vitals, text="100%", width=5, font=("Consolas", 8))
        self.ki_hud_lbl.pack(side=tk.LEFT, padx=(0, 6))

        ttk.Label(vitals, text="Stam:", foreground="#facc15", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        self.stam_hud_bar = ttk.Progressbar(vitals, length=75, maximum=100)
        self.stam_hud_bar.pack(side=tk.LEFT, padx=(2, 3))
        self.stam_hud_lbl = ttk.Label(vitals, text="100%", width=5, font=("Consolas", 8))
        self.stam_hud_lbl.pack(side=tk.LEFT, padx=(0, 8))

        ttk.Label(vitals, text="Hunger:", foreground="#fb923c", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        self.hunger_bar = ttk.Progressbar(vitals, length=72, maximum=100)
        self.hunger_bar.pack(side=tk.LEFT, padx=(2, 3))
        self.hunger_lbl = ttk.Label(vitals, text="100%", width=5, font=("Consolas", 8))
        self.hunger_lbl.pack(side=tk.LEFT, padx=(0, 6))

        ttk.Label(vitals, text="Thirst:", foreground="#60a5fa", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        self.thirst_bar = ttk.Progressbar(vitals, length=72, maximum=100)
        self.thirst_bar.pack(side=tk.LEFT, padx=(2, 3))
        self.thirst_lbl = ttk.Label(vitals, text="100%", width=5, font=("Consolas", 8))
        self.thirst_lbl.pack(side=tk.LEFT, padx=(0, 6))

        ttk.Label(vitals, text="Fatigue:", foreground="#a78bfa", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        self.sleep_bar = ttk.Progressbar(vitals, length=72, maximum=100)
        self.sleep_bar.pack(side=tk.LEFT, padx=(2, 3))
        self.sleep_lbl = ttk.Label(vitals, text="100%", width=5, font=("Consolas", 8))
        self.sleep_lbl.pack(side=tk.LEFT, padx=(0, 6))

        ttk.Label(vitals, text="Hygiene:", foreground="#67e8f9", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        self.hygiene_bar = ttk.Progressbar(vitals, length=72, maximum=100)
        self.hygiene_bar.pack(side=tk.LEFT, padx=(2, 3))
        self.hygiene_lbl = ttk.Label(vitals, text="100%", width=5, font=("Consolas", 8))
        self.hygiene_lbl.pack(side=tk.LEFT, padx=(0, 6))

        self.net_hud_lbl = ttk.Label(vitals, text="SOLO (1)", foreground="#93c5fd", font=("Consolas", 9, "bold"))
        self.net_hud_lbl.pack(side=tk.LEFT, padx=4)

        self.weight_hud_lbl = ttk.Label(vitals, text="Weights: 0kg", foreground="#34d399", font=("Consolas", 9, "bold"))
        self.weight_hud_lbl.pack(side=tk.RIGHT, padx=6)

        main = ttk.PanedWindow(self.game_shell, orient=tk.HORIZONTAL)
        main.pack(fill=tk.BOTH, expand=True, padx=6, pady=4)

        left_frame = ttk.Frame(main, width=780)
        main.add(left_frame, weight=3)

        loc_box = ttk.LabelFrame(left_frame, text="Current Location, Sub-Areas & Travel", padding=8)
        loc_box.pack(fill=tk.X, pady=(0, 6))
        self.loc_title = ttk.Label(loc_box, text="", font=("Segoe UI", 11, "bold"), foreground="#38bdf8")
        self.loc_title.pack(anchor=tk.W)
        self.loc_desc = ttk.Label(loc_box, text="", wraplength=740, justify=tk.LEFT)
        self.loc_desc.pack(anchor=tk.W, pady=(2, 6))

        travel_row = ttk.Frame(loc_box)
        travel_row.pack(fill=tk.X)
        ttk.Label(travel_row, text="Area:").pack(side=tk.LEFT)
        self.area_combo = ttk.Combobox(travel_row, state="readonly", width=26)
        self.area_combo.pack(side=tk.LEFT, padx=3)
        self.area_combo.bind("<<ComboboxSelected>>", lambda e: self._on_combo_pick("area", self.area_combo))
        ttk.Button(travel_row, text="Travel Area", command=self.travel_area).pack(side=tk.LEFT, padx=2)

        ttk.Label(travel_row, text="Sub-Area:").pack(side=tk.LEFT, padx=(8, 2))
        self.subarea_combo = ttk.Combobox(travel_row, state="readonly", width=26)
        self.subarea_combo.pack(side=tk.LEFT, padx=2)
        self.subarea_combo.bind("<<ComboboxSelected>>", lambda e: self._on_combo_pick("sub_area", self.subarea_combo))
        ttk.Button(travel_row, text="Enter/Exit", command=self.toggle_sub_area).pack(side=tk.LEFT, padx=2)

        self.ship_row = ttk.Frame(loc_box)
        self.ship_row.pack(fill=tk.X, pady=(5, 0))
        ttk.Label(self.ship_row, text="Ship Planet:").pack(side=tk.LEFT)
        self.planet_combo = ttk.Combobox(self.ship_row, state="readonly", width=24)
        self.planet_combo.pack(side=tk.LEFT, padx=4)
        self.planet_combo.bind("<<ComboboxSelected>>", lambda e: self._on_combo_pick("planet", self.planet_combo))
        self.launch_ship_btn = ttk.Button(self.ship_row, text="Launch Ship", style="Accent.TButton", command=self.launch_ship)
        self.launch_ship_btn.pack(side=tk.LEFT, padx=2)
        self.transit_lbl = ttk.Label(self.ship_row, text="", foreground="#fbbf24", font=("Consolas", 9, "bold"))
        self.transit_lbl.pack(side=tk.LEFT, padx=8)

        act_bar = ttk.LabelFrame(left_frame, text="Actions & Training", padding=6)
        act_bar.pack(fill=tk.X, pady=(0, 6))

        self.act_row1 = ttk.Frame(act_bar)
        self.act_row1.pack(fill=tk.X, pady=2)
        self.train_btn = ttk.Button(self.act_row1, text="Train: OFF", command=self.toggle_train_mode)
        self.suppress_btn = ttk.Button(self.act_row1, text="Suppress: OFF", command=self.toggle_suppress_mode)
        self.destroy_area_btn = ttk.Button(self.act_row1, text="Destroy Area", style="Danger.TButton", command=self.initiate_area_destruction)
        self.destroy_planet_btn = ttk.Button(self.act_row1, text="Destroy Planet", style="Danger.TButton", command=self.initiate_planet_destruction)
        self.summon_dragon_btn = ttk.Button(self.act_row1, text="Summon the Dragon", style="Accent.TButton", command=self.summon_dragon_dialog)

        self.act_row2 = ttk.Frame(act_bar)
        self.act_row2.pack(fill=tk.X, pady=2)
        self.rest_sleep_btn = ttk.Button(self.act_row2, text="Rest", command=self.toggle_rest_mode)
        self.rest_sleep_btn.pack(side=tk.LEFT, padx=2)
        self.bath_btn = ttk.Button(self.act_row2, text="Take Bath", command=self.take_bath)
        self.bath_btn.pack(side=tk.LEFT, padx=2)
        self.healing_chamber_btn = ttk.Button(self.act_row2, text="Healing Chamber", command=self.use_healing_chamber)
        self.healing_chamber_btn.pack(side=tk.LEFT, padx=2)
        self.medical_treatment_btn = ttk.Button(self.act_row2, text="Medical Treatment", command=self.use_medical_facility_treatment)
        self.medical_treatment_btn.pack(side=tk.LEFT, padx=2)
        self.status_note_lbl = ttk.Label(self.act_row2, text="", foreground="#fbbf24", font=("Consolas", 9, "bold"))
        self.status_note_lbl.pack(side=tk.LEFT, padx=8)

        bottom_split = ttk.PanedWindow(left_frame, orient=tk.VERTICAL)
        bottom_split.pack(fill=tk.BOTH, expand=True)

        log_box = ttk.LabelFrame(bottom_split, text="Adventure, Story & Combat Feed", padding=6)
        bottom_split.add(log_box, weight=3)
        self.feed = tk.Text(log_box, height=10, wrap=tk.WORD, state=tk.DISABLED, bg="#090d16", fg="#e2e8f0", font=("Consolas", 9))
        self.feed.pack(fill=tk.BOTH, expand=True)

        chat_box_frame = ttk.LabelFrame(bottom_split, text="World Chat (Say & Emote = Sub-Area | Shout = Area | OOC = Global)", padding=6)
        bottom_split.add(chat_box_frame, weight=2)
        self.chat_box = tk.Text(chat_box_frame, height=6, wrap=tk.WORD, state=tk.DISABLED, bg="#090d16", fg="#93c5fd", font=("Consolas", 9))
        self.chat_box.pack(fill=tk.BOTH, expand=True)
        self._render_chat_log()

        chat_inp_row = ttk.Frame(chat_box_frame)
        chat_inp_row.pack(fill=tk.X, pady=(4, 0))
        ttk.Label(chat_inp_row, text="Channel:").pack(side=tk.LEFT)
        self.chat_mode_cb = ttk.Combobox(chat_inp_row, values=["Say", "Emote", "Shout", "OOC"], state="readonly", width=9)
        self.chat_mode_cb.set("Say")
        self.chat_mode_cb.pack(side=tk.LEFT, padx=(2, 6))
        self.chat_entry = tk.Entry(chat_inp_row, bg="#182033", fg="#f8fafc", insertbackground="#fbbf24", font=("Segoe UI", 9))
        self.chat_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        self.chat_entry.bind("<Return>", self.send_chat_msg)
        ttk.Button(chat_inp_row, text="Send Chat", command=self.send_chat_msg).pack(side=tk.RIGHT)

        right_frame = ttk.Frame(main, width=620)
        main.add(right_frame, weight=2)

        portrait_panel = ttk.LabelFrame(right_frame, text="Character Portrait", padding=6)
        portrait_panel.pack(fill=tk.X, pady=(0, 6))
        p_inner = ttk.Frame(portrait_panel)
        p_inner.pack(fill=tk.X)
        self.portrait_canvas = tk.Canvas(p_inner, width=104, height=104, bg="#090d16", highlightthickness=2, highlightbackground="#f59e0b")
        self.portrait_canvas.pack(side=tk.LEFT, padx=(0, 10))
        self.portrait_meta = ttk.Label(p_inner, text="", justify=tk.LEFT, wraplength=440)
        self.portrait_meta.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.right_nb = ttk.Notebook(right_frame)
        self.right_nb.pack(fill=tk.BOTH, expand=True)

        # 1. Area Entities Tab
        self.tab_area = ttk.Frame(self.right_nb, padding=8)
        self.right_nb.add(self.tab_area, text="Area")
        ent_hdr = ttk.Frame(self.tab_area)
        ent_hdr.pack(fill=tk.X, pady=(0, 4))
        ttk.Label(ent_hdr, text="Entities in Current Area", font=("Segoe UI", 10, "bold"), foreground="#38bdf8").pack(side=tk.LEFT)
        ttk.Label(ent_hdr, text="(Right-click to Interact, Scan with Scouter, Fight, or Join Battle)", foreground="#94a3b8", font=("Segoe UI", 8)).pack(side=tk.RIGHT)

        tree_style = ttk.Style(self.root)
        tree_style.configure("Entity.Treeview", background="#101726", foreground="#f8fafc", fieldbackground="#101726", rowheight=26, font=("Segoe UI", 9))
        tree_style.configure("Entity.Treeview.Heading", background="#1e293b", foreground="#fbbf24", font=("Segoe UI", 9, "bold"))
        tree_style.map("Entity.Treeview", background=[("selected", "#f59e0b")], foreground=[("selected", "#0f172a")])

        self.entity_tree = ttk.Treeview(
            self.tab_area,
            columns=("category", "name", "status"),
            show="headings",
            height=14,
            style="Entity.Treeview",
        )
        self.entity_tree.heading("category", text="Category")
        self.entity_tree.heading("name", text="Name")
        self.entity_tree.heading("status", text="Notes / Status")
        self.entity_tree.column("category", width=115, anchor=tk.W)
        self.entity_tree.column("name", width=220, anchor=tk.W)
        self.entity_tree.column("status", width=215, anchor=tk.W)
        self.entity_tree.pack(fill=tk.BOTH, expand=True)
        self.entity_tree.bind("<Button-3>", self.on_entity_right_click)
        self.entity_tree.bind("<Button-2>", self.on_entity_right_click)
        self.entity_tree_meta = {}

        # 2. Inventory Tab
        self.tab_inv = ttk.Frame(self.right_nb, padding=8)
        self.right_nb.add(self.tab_inv, text="Inventory")
        inv_head = ttk.Frame(self.tab_inv)
        inv_head.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(inv_head, text="INVENTORY", font=("Segoe UI", 12, "bold"), foreground="#fbbf24").pack(side=tk.LEFT)
        self.inv_count_lbl = ttk.Label(inv_head, text="0 items", foreground="#94a3b8")
        self.inv_count_lbl.pack(side=tk.RIGHT)
        inv_wrap = ttk.Frame(self.tab_inv)
        inv_wrap.pack(fill=tk.BOTH, expand=True)
        self.inv_listbox = ttk.Treeview(inv_wrap, columns=("category", "quantity", "status"), show="tree headings", height=13, style="Entity.Treeview")
        self.inv_listbox.heading("#0", text="Item")
        self.inv_listbox.heading("category", text="Type")
        self.inv_listbox.heading("quantity", text="Qty")
        self.inv_listbox.heading("status", text="Details")
        self.inv_listbox.column("#0", width=255)
        self.inv_listbox.column("category", width=85, anchor=tk.CENTER)
        self.inv_listbox.column("quantity", width=45, anchor=tk.CENTER)
        self.inv_listbox.column("status", width=260)
        inv_scroll = ttk.Scrollbar(inv_wrap, orient=tk.VERTICAL, command=self.inv_listbox.yview)
        self.inv_listbox.configure(yscrollcommand=inv_scroll.set)
        self.inv_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        inv_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.inv_listbox.bind("<Button-3>", self.on_inv_right_click)
        self.inv_listbox.bind("<Button-2>", self.on_inv_right_click)
        self.inv_listbox.bind("<Double-1>", self.on_inv_right_click)
        for _rarity,_color in RARITY_COLORS.items():
            self.inv_listbox.tag_configure(_rarity,foreground=_color)
        self.inv_listbox.bind("<Motion>", self.on_inventory_hover)
        self.inv_listbox.bind("<Leave>", self.hide_inventory_tooltip)
        self.inv_item_keys = []
        self.equip_summary_lbl = ttk.Label(self.tab_inv, text="", wraplength=540, foreground="#fbbf24", font=("Consolas", 9))
        self.equip_summary_lbl.pack(anchor=tk.W, pady=(8, 0))

        # 3. Stats & Forms Tab
        self.tab_stats = ttk.Frame(self.right_nb, padding=8)
        self.right_nb.add(self.tab_stats, text="Stats")
        self.pl_banner_lbl = ttk.Label(self.tab_stats, text="", font=("Segoe UI", 10, "bold"), foreground="#fbbf24")
        self.pl_banner_lbl.pack(anchor=tk.W, pady=(0, 6))
        self.training_recommendation_lbl = ttk.Label(self.tab_stats, text="Recommended Weight: — | Recommended Gravity: —", font=("Segoe UI", 9, "bold"), foreground="#67e8f9")
        self.training_recommendation_lbl.pack(anchor=tk.W, pady=(0, 6))
        racial_box = ttk.LabelFrame(self.tab_stats, text="RACIAL TRAITS — Hover for Mechanics", padding=6)
        racial_box.pack(fill=tk.X, pady=(0, 6))
        self.racial_traits_tree = ttk.Treeview(racial_box, columns=("trait", "effect"), show="headings", height=4, style="Entity.Treeview")
        self.racial_traits_tree.heading("trait", text="Racial Trait")
        self.racial_traits_tree.heading("effect", text="Mechanical Summary")
        self.racial_traits_tree.column("trait", width=175, anchor=tk.W)
        self.racial_traits_tree.column("effect", width=360, anchor=tk.W)
        self.racial_traits_tree.pack(fill=tk.X, expand=False)
        self.racial_traits_tree.bind("<Motion>", self._on_racial_trait_hover)
        self.racial_traits_tree.bind("<Leave>", self._hide_racial_trait_hover)
        self._racial_tip = None
        self._racial_tip_trait = None

        cards_row = ttk.Frame(self.tab_stats)
        cards_row.pack(fill=tk.X, pady=(0, 6))
        self.stat_cards = {}
        for st_key, st_label, col in [("str", "STRENGTH", "#f87171"), ("vit", "VITALITY", "#34d399"), ("ki", "KI POWER", "#38bdf8"), ("spd", "SPEED", "#fbbf24")]:
            box = ttk.LabelFrame(cards_row, text=st_label, padding=6)
            box.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)
            val_lbl = ttk.Label(box, text="25", font=("Consolas", 11, "bold"), foreground=col)
            val_lbl.pack()
            btn = ttk.Button(box, text="+2 Pts", command=lambda s=st_key: self.alloc_stat(s))
            btn.pack(pady=(4, 0))
            self.stat_cards[st_key] = (val_lbl, btn)

        cards_row2 = ttk.Frame(self.tab_stats)
        cards_row2.pack(fill=tk.X, pady=(0, 6))

        box_lvl = ttk.LabelFrame(cards_row2, text="LEVEL & XP", padding=6)
        box_lvl.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)
        self.card_lvl_lbl = ttk.Label(box_lvl, text="Lv 1", font=("Consolas", 10, "bold"), foreground="#a78bfa")
        self.card_lvl_lbl.pack()
        self.card_xp_lbl = ttk.Label(box_lvl, text="0 / 100 XP (1.0x)", font=("Consolas", 8), foreground="#cbd5e1")
        self.card_xp_lbl.pack()

        box_age = ttk.LabelFrame(cards_row2, text="AGE & KILLS", padding=6)
        box_age.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)
        self.card_age_lbl = ttk.Label(box_age, text="12.0y", font=("Consolas", 10, "bold"), foreground="#fb923c")
        self.card_age_lbl.pack()
        self.card_kills_lbl = ttk.Label(box_age, text="NPC: 0 | Player: 0", font=("Consolas", 8), foreground="#cbd5e1")
        self.card_kills_lbl.pack()

        box_inj = ttk.LabelFrame(cards_row2, text="CONDITION", padding=6)
        box_inj.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)
        self.card_inj_lbl = ttk.Label(box_inj, text="Healthy", font=("Consolas", 10, "bold"), foreground="#34d399")
        self.card_inj_lbl.pack()
        self.card_pool_lbl = ttk.Label(box_inj, text="HP 100% | Ki 100% | Stam 100%", font=("Consolas", 8), foreground="#cbd5e1")
        self.card_pool_lbl.pack()

        injury_frame = ttk.LabelFrame(self.tab_stats, text="INJURY MAP", padding=6)
        injury_frame.pack(fill=tk.X, pady=(0, 6))
        self.injury_diagram = tk.Canvas(injury_frame, width=230, height=245, bg="#0b1220", highlightthickness=1, highlightbackground="#334155")
        self.injury_diagram.pack(anchor=tk.CENTER, padx=8, pady=4)
        # Gender-aware graphic-only injury map; neuter characters use the male silhouette.
        self.injury_shape_ids = {}
        self._injury_diagram_gender = None
        self._draw_injury_diagram("Male")


        # Skills are separated from Stats to keep the character overview uncluttered.
        self.tab_skills = ttk.Frame(self.right_nb, padding=8)
        self.right_nb.add(self.tab_skills, text="Skills")


        skills_box = ttk.LabelFrame(self.tab_skills, text="Learned Skills & Masteries (Lv 1–100)", padding=6)
        skills_box.pack(fill=tk.BOTH, expand=True, pady=(0, 6))
        self.skills_mastery_tree = ttk.Treeview(
            skills_box,
            columns=("skill", "type", "mastery", "cost"),
            show="headings",
            height=12,
            style="Entity.Treeview",
        )
        self.skills_mastery_tree.heading("skill", text="Technique")
        self.skills_mastery_tree.heading("type", text="Type")
        self.skills_mastery_tree.heading("mastery", text="Mastery")
        self.skills_mastery_tree.heading("cost", text="Cost / Regen")
        self.skills_mastery_tree.column("skill", width=210, anchor=tk.W)
        self.skills_mastery_tree.column("type", width=85, anchor=tk.W)
        self.skills_mastery_tree.column("mastery", width=95, anchor=tk.CENTER)
        self.skills_mastery_tree.column("cost", width=135, anchor=tk.W)
        self.skills_mastery_tree.pack(fill=tk.BOTH, expand=True)

        tf_frame = ttk.LabelFrame(self.tab_skills, text="Unlocked Transformations", padding=6)
        tf_frame.pack(fill=tk.X)
        self.tf_combo = ttk.Combobox(tf_frame, state="readonly", width=28)
        self.tf_combo.pack(side=tk.LEFT, padx=4)
        self.tf_combo.bind("<<ComboboxSelected>>", lambda e: self._on_combo_pick("transform", self.tf_combo))
        ttk.Button(tf_frame, text="Transform / Revert", command=self.toggle_transform).pack(side=tk.LEFT, padx=4)

        # 4. Ship Tab
        self.tab_ship = ttk.Frame(self.right_nb, padding=8)
        self.ship_card = ttk.LabelFrame(self.tab_ship, text="Starship Hangar & Gravity Module", padding=10)
        self.ship_card.pack(fill=tk.BOTH, expand=True)
        self.ship_text = tk.Text(self.ship_card, height=10, wrap=tk.WORD, state=tk.DISABLED, bg="#090d16", fg="#bae6fd", font=("Consolas", 9), relief="flat", padx=8, pady=8)
        self.ship_text.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
        ship_btns = ttk.Frame(self.ship_card)
        ship_btns.pack(fill=tk.X)
        ttk.Button(ship_btns, text="Install Ship Gravitron", command=self.upgrade_ship_grav).pack(side=tk.LEFT, padx=2)
        ttk.Button(ship_btns, text="Set Gravity", command=self.set_ship_gravity).pack(side=tk.LEFT, padx=2)
        ttk.Button(ship_btns, text="Toggle Gravitron", command=self.toggle_ship_gravity).pack(side=tk.LEFT, padx=2)
        ttk.Button(ship_btns, text="Launch to Planet", style="Accent.TButton", command=self.launch_ship).pack(side=tk.LEFT, padx=4)

        # 5. Housing Tab
        self.tab_housing = ttk.Frame(self.right_nb, padding=8)
        self.housing_card = ttk.LabelFrame(self.tab_housing, text="Owned Residences, Gravity Chamber & Furnishings", padding=10)
        self.housing_card.pack(fill=tk.BOTH, expand=True)
        self.housing_text = tk.Text(self.housing_card, height=6, wrap=tk.WORD, state=tk.DISABLED, bg="#090d16", fg="#fde68a", font=("Consolas", 9), relief="flat", padx=8, pady=6)
        self.housing_text.pack(fill=tk.X, pady=(0, 6))

        furn_frame = ttk.LabelFrame(self.housing_card, text="Placed Furniture in Current Home (Select & Remove to Return to Bag)", padding=6)
        furn_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 6))
        self.home_furniture_lb = tk.Listbox(furn_frame, height=6, bg="#101726", fg="#f8fafc", selectbackground="#f59e0b", selectforeground="#0f172a", font=("Segoe UI", 9))
        self.home_furniture_lb.pack(fill=tk.BOTH, expand=True)

        home_btns = ttk.Frame(self.housing_card)
        home_btns.pack(fill=tk.X)
        ttk.Button(home_btns, text="Remove Selected Furniture", command=self.remove_placed_furniture).pack(side=tk.LEFT, padx=2)
        ttk.Button(home_btns, text="Install Home Gravitron", command=self.upgrade_home_grav).pack(side=tk.LEFT, padx=2)
        ttk.Button(home_btns, text="Set Gravity", command=self.set_home_gravity).pack(side=tk.LEFT, padx=2)
        ttk.Button(home_btns, text="Toggle Gravitron", command=self.toggle_home_gravity).pack(side=tk.LEFT, padx=2)
        ttk.Button(home_btns, text="Open Storage", command=self.open_home_storage).pack(side=tk.LEFT, padx=2)
        self.visit_lock_btn = ttk.Button(home_btns, text="Visit / Lock Units", command=self.manage_units_dialog)

        # 6. Party Tab
        self.tab_party = ttk.Frame(self.right_nb, padding=8)
        self.right_nb.add(self.tab_party, text="Party")
        self.party_banner = ttk.Label(self.tab_party, text="", font=("Segoe UI", 10, "bold"), foreground="#38bdf8")
        self.party_banner.pack(anchor=tk.W, pady=(0, 6))
        self.party_roster_frame = ttk.LabelFrame(self.tab_party, text="Active Party Roster", padding=8)
        self.party_text = tk.Text(self.party_roster_frame, height=10, wrap=tk.WORD, state=tk.DISABLED, bg="#090d16", fg="#e2e8f0", font=("Consolas", 9), relief="flat", padx=8, pady=6)
        self.party_text.pack(fill=tk.BOTH, expand=True)

        p_btns = ttk.Frame(self.tab_party)
        p_btns.pack(fill=tk.X, pady=6)
        ttk.Button(p_btns, text="Invite to Party", style="Accent.TButton", command=self.invite_to_party_dialog).pack(side=tk.LEFT, padx=2)
        ttk.Button(p_btns, text="Kick Party Member", command=self.kick_party_member_dialog).pack(side=tk.LEFT, padx=2)
        ttk.Button(p_btns, text="Disband Party", command=self.disband_party).pack(side=tk.LEFT, padx=2)

        # 7. Online Players Tab
        self.tab_players = ttk.Frame(self.right_nb, padding=8)
        self.right_nb.add(self.tab_players, text="Players")
        ttk.Label(self.tab_players, text="Fighters Currently Active & Where They Are Located:", font=("Segoe UI", 10, "bold"), foreground="#34d399").pack(anchor=tk.W, pady=(0, 6))
        self.players_text = tk.Text(self.tab_players, height=14, wrap=tk.WORD, state=tk.DISABLED, bg="#090d16", fg="#e2e8f0", font=("Consolas", 9), relief="flat", padx=8, pady=8)
        self.players_text.pack(fill=tk.BOTH, expand=True)

        # 8. World Events Tab
        self.tab_events = ttk.Frame(self.right_nb, padding=8)
        self.right_nb.add(self.tab_events, text="Events")

        self.budokai_card = ttk.LabelFrame(self.tab_events, text="WORLD TOURNAMENT — BUDOKAI TENKAICHI (Every 4 IRL Hours)", padding=8)
        self.budokai_card.pack(fill=tk.X, pady=(0, 6))
        self.budokai_lbl = ttk.Label(self.budokai_card, text="", font=("Consolas", 9), foreground="#f9a8d4", wraplength=540, justify=tk.LEFT)
        self.budokai_lbl.pack(anchor=tk.W, pady=(0, 4))
        self.enter_budokai_btn = ttk.Button(self.budokai_card, text="Enter Active Budokai", style="Accent.TButton", command=self.run_budokai)

        self.moon_card = ttk.LabelFrame(self.tab_events, text="LUNAR CYCLE & FULL MOON (Every 6 Hours · Earth Only)", padding=8)
        self.moon_card.pack(fill=tk.X, pady=(0, 6))
        self.moon_lbl = ttk.Label(self.moon_card, text="", font=("Consolas", 9), foreground="#fde68a", wraplength=540, justify=tk.LEFT)
        self.moon_lbl.pack(anchor=tk.W, pady=(0, 4))
        self.moon_btn = ttk.Button(self.moon_card, text="Look At Full Moon", command=self.full_moon_action)

        self.senzu_card = ttk.LabelFrame(self.tab_events, text="KORIN’S SENZU BEAN CROP (Every 30 Minutes · Korin’s Tower)", padding=8)
        self.senzu_card.pack(fill=tk.X, pady=(0, 6))
        self.senzu_lbl = ttk.Label(self.senzu_card, text="", font=("Consolas", 9), foreground="#86efac", wraplength=540, justify=tk.LEFT)
        self.senzu_lbl.pack(anchor=tk.W)

        self.invasion_card = ttk.LabelFrame(self.tab_events, text="INVASION EVENT (Hourly Galactic Boss — 20m Window)", padding=8)
        self.invasion_card.pack(fill=tk.X, pady=(0, 6))
        self.invasion_lbl = ttk.Label(self.invasion_card, text="", font=("Consolas", 9), foreground="#fca5a5", wraplength=540, justify=tk.LEFT)
        self.invasion_lbl.pack(anchor=tk.W)

        self.dragonballs_card = ttk.LabelFrame(self.tab_events, text="DRAGON BALL CYCLES", padding=8)
        self.dragonballs_card.pack(fill=tk.X, pady=(0, 6))
        self.dragonballs_lbl = ttk.Label(self.dragonballs_card, text="", font=("Consolas", 9), foreground="#86efac", wraplength=540, justify=tk.LEFT)
        self.dragonballs_lbl.pack(anchor=tk.W)

        self.champ_card = ttk.LabelFrame(self.tab_events, text="CURRENT TOURNAMENT CHAMPION", padding=8)
        self.champ_card.pack(fill=tk.X)
        self.champ_lbl = ttk.Label(self.champ_card, text="", font=("Segoe UI", 10, "bold"), foreground="#fbbf24")
        self.champ_lbl.pack(anchor=tk.W)

        # 9. Saga Tab
        self.tab_saga = ttk.Frame(self.right_nb, padding=8)
        self.right_nb.add(self.tab_saga, text="Saga")
        ttk.Label(self.tab_saga, text="Story Sagas (Select an unlocked Saga to set it Active):", font=("Segoe UI", 10, "bold"), foreground="#fbbf24").pack(anchor=tk.W, pady=(0, 4))
        self.saga_tree = ttk.Treeview(
            self.tab_saga,
            columns=("saga", "location", "status"),
            show="headings",
            height=7,
            style="Entity.Treeview",
        )
        self.saga_tree.heading("saga", text="Saga")
        self.saga_tree.heading("location", text="Required Location")
        self.saga_tree.heading("status", text="Status")
        self.saga_tree.column("saga", width=160, anchor=tk.W)
        self.saga_tree.column("location", width=215, anchor=tk.W)
        self.saga_tree.column("status", width=145, anchor=tk.W)
        self.saga_tree.pack(fill=tk.X, pady=(0, 6))

        self.saga_detail_text = tk.Text(self.tab_saga, height=6, wrap=tk.WORD, state=tk.DISABLED, bg="#090d16", fg="#e2e8f0", font=("Consolas", 9), relief="flat", padx=8, pady=6)
        self.saga_detail_text.pack(fill=tk.BOTH, expand=True, pady=(0, 6))

        saga_btns = ttk.Frame(self.tab_saga)
        saga_btns.pack(fill=tk.X)
        ttk.Button(saga_btns, text="Set Selected Saga Active", style="Accent.TButton", command=self.select_active_saga).pack(side=tk.LEFT, padx=2)
        ttk.Button(saga_btns, text="Start / Advance Active Saga", command=self.run_story_saga_step).pack(side=tk.LEFT, padx=4)
        ttk.Button(saga_btns, text="Fuse", command=self.fuse_dialog).pack(side=tk.RIGHT, padx=2)

    def get_lunar_phase_info(self, now=None, planet="Earth"):
        if now is None:
            now = time.time()
        if planet != "Earth":
            return False, 0.0, "No lunar cycle (Earth only)"
        elapsed = now % FULL_MOON_CYCLE_SECONDS
        rem = FULL_MOON_CYCLE_SECONDS - elapsed
        moon_active = elapsed < FULL_MOON_ACTIVE_SECONDS
        frac = elapsed / FULL_MOON_CYCLE_SECONDS
        if moon_active:
            phase_name = "FULL MOON (Peak Transformation Window!)"
        elif frac < 0.125:
            phase_name = "Waning Gibbous"
        elif frac < 0.25:
            phase_name = "Third Quarter"
        elif frac < 0.375:
            phase_name = "Waning Crescent"
        elif frac < 0.50:
            phase_name = "New Moon"
        elif frac < 0.625:
            phase_name = "Waxing Crescent"
        elif frac < 0.75:
            phase_name = "First Quarter"
        else:
            phase_name = "Waxing Gibbous (Approaching Full Moon)"
        return moon_active, rem, phase_name

    def get_event_statuses(self, now=None, planet="Earth"):
        if now is None:
            now = time.time()
        elapsed_b = now % BUDOKAI_CYCLE_SECONDS
        budokai_rem = BUDOKAI_CYCLE_SECONDS - elapsed_b
        budokai_active = elapsed_b < BUDOKAI_ACTIVE_SECONDS
        in_grace = budokai_active and (elapsed_b < BUDOKAI_GRACE_SECONDS)
        grace_rem = max(0.0, BUDOKAI_GRACE_SECONDS - elapsed_b) if in_grace else 0.0

        moon_active, moon_rem, moon_phase = self.get_lunar_phase_info(now, planet)

        elapsed_inv = now % INVASION_CYCLE_SECONDS
        inv_rem = INVASION_CYCLE_SECONDS - elapsed_inv
        inv_boss = self.state.get("invasion_boss")
        inv_active = bool(inv_boss and now < inv_boss.get("expires_at", 0))
        return budokai_active, budokai_rem, in_grace, grace_rem, moon_active, moon_rem, moon_phase, inv_active, inv_rem

    def _clear_invasion_troops(self, invasion):
        if not invasion:
            return
        planet = invasion.get("planet")
        area = invasion.get("area")
        if planet not in PLANETS or area not in PLANETS[planet].get("areas", {}):
            return
        area_npcs = PLANETS[planet]["areas"][area].get("npcs", [])
        for troop_name in invasion.get("troop_names", []):
            while troop_name in area_npcs:
                area_npcs.remove(troop_name)
            NPCS_DB.pop(troop_name, None)
            self.state.get("dead_npcs", {}).pop(f"{planet}:{area}:{troop_name}", None)

    def _update_invasion_event(self, now):
        slot = int(now // INVASION_CYCLE_SECONDS)
        elapsed = now % INVASION_CYCLE_SECONDS
        inv = self.state.get("invasion_boss")

        if inv and now >= inv.get("expires_at", 0):
            self.log(f"INVASION ENDED: {inv['name']} has departed from {inv['area']} ({inv['planet']}).")
            self._clear_invasion_troops(inv)
            self.state["invasion_boss"] = None
            inv = None

        if self.state.get("last_invasion_slot", -1) != slot and elapsed < INVASION_ACTIVE_SECONDS:
            self.state["last_invasion_slot"] = slot
            mortal_planets = [p for p, d in PLANETS.items() if not d.get("is_otherworld") and not self.state.get("planet_destroyed", {}).get(p, {}).get("destroyed")]
            if not mortal_planets:
                mortal_planets = ["Earth"]
            p_pick = random.choice(mortal_planets)
            valid_areas = [a for a in PLANETS[p_pick]["areas"].keys() if not self.is_location_destroyed(p_pick, a)]
            if not valid_areas:
                valid_areas = list(PLANETS[p_pick]["areas"].keys())
            a_pick = random.choice(valid_areas)

            chars = self.state.get("characters", [])
            if chars:
                pls = [compute_pl(ch, True) for ch in chars]
                if len(pls) == 1:
                    boss_pl = max(120, int(pls[0] * random.uniform(0.85, 1.0)))
                else:
                    avg_pl = sum(pls) / len(pls)
                    boss_pl = max(120, int(avg_pl))
            else:
                boss_pl = 500

            race_pick = random.choice(list(RACES.keys()))
            gender_pick = random.choice(RACES[race_pick]["genders"])
            boss_name = f"{random.choice(INVASION_FIRST_NAMES)} {random.choice(INVASION_TITLES)}"
            drop_pool = ["invader_battle_armor", "invader_overlord_cape", "invader_omega_scouter", "king_kai_gi_1000", "heavy_weights"]
            _boss_armor_set = random.choice(list(ARMOR_SETS))
            _boss_armor_pool = [k for k in ARMOR_ITEM_KEYS[_boss_armor_set] if ITEMS_DB[k]["armor_tier"] in (18,19,20)]
            _boss_armor_reward = random.choice(_boss_armor_pool)
            _troop_names = []
            _area_npcs = PLANETS[p_pick]["areas"][a_pick].setdefault("npcs", [])
            for _troop_idx, _troop_title in enumerate(("Shock Trooper", "Invasion Enforcer", "Elite Vanguard"), 1):
                _troop_name = f"{boss_name} — {_troop_title}"
                _troop_names.append(_troop_name)
                _troop_pl = max(1000000, int(boss_pl * (0.025 * _troop_idx)))
                NPCS_DB[_troop_name] = {"role":"enemy","hostile":True,"is_monster":False,"is_invasion_npc":True,
                    "pl":_troop_pl,"race":race_pick,"reward_zeni":max(2500,int(_troop_pl*0.025)),
                    "xp":max(1200,int(_troop_pl*0.012)),"desc":f"An invasion soldier serving {boss_name}. Defeating invasion troops can yield Tier 11–17 armor."}
                if _troop_name not in _area_npcs:
                    _area_npcs.append(_troop_name)
            boss_obj = {
                "name": boss_name,
                "race": race_pick,
                "gender": gender_pick,
                "pl": boss_pl,
                "planet": p_pick,
                "area": a_pick,
                "expires_at": now + INVASION_ACTIVE_SECONDS,
                "drop_item": random.choice(drop_pool),
                "armor_drop_item": _boss_armor_reward,
                "troop_names": _troop_names,
                "reward_zeni": max(5000, int(min(250000, boss_pl * 0.5))),
                "reward_xp": max(500, int(min(50000, boss_pl * 0.15))),
            }
            self.state["invasion_boss"] = boss_obj
            self.log(f"INVASION ALERT! {boss_name} ({gender_pick} {race_pick}) has invaded {a_pick} on {p_pick} for 20 minutes!")

    def format_duration(self, secs):
        secs = max(0, int(secs))
        h = secs // 3600
        m = (secs % 3600) // 60
        s = secs % 60
        if h > 0:
            return f"{h}h {m}m {s}s"
        return f"{m}m {s}s"

    def is_location_destroyed(self, planet, area):
        if self.state.get("planet_destroyed", {}).get(planet, {}).get("destroyed"):
            return True
        if self.state.get("world_damage", {}).get(f"{planet}:{area}", {}).get("destroyed"):
            return True
        return False

    def _get_owned_home_in_area(self, char, planet, area):
        for prop in char.get("owned_properties", []):
            if prop.get("planet") == planet and prop.get("area") == area:
                return prop
        if char.get("home_planet") == planet and char.get("home_area") == area and char.get("home_tier"):
            return {
                "id": f"{planet}:{area}:{char.get('home_unit') or 'Home'}",
                "tier": char["home_tier"],
                "planet": planet,
                "area": area,
                "unit": char.get("home_unit") or "Home",
                "furniture": char.get("furniture", []),
                "gravitron": char.get("home_gravitron"),
            }
        return None

    def _get_dynamic_sub_areas(self, char, planet, area):
        base_subs = list(PLANETS[planet]["areas"][area].get("sub_areas", []))
        prop = self._get_owned_home_in_area(char, planet, area)
        if prop:
            tier_label = HOUSING_LIMITS.get(prop["tier"], {}).get("name", "Home")
            home_sub = f"My {tier_label} ({prop['unit']})"
            if home_sub not in base_subs:
                base_subs.append(home_sub)
        return base_subs

    def _is_inside_owned_home(self, char):
        sub_a = char.get("sub_area") or ""
        if not sub_a.startswith("My "):
            return None
        return self._get_owned_home_in_area(char, char["planet"], char["area"])

    def get_area_npcs(self, planet, area, sub_area=None):
        a_info = PLANETS[planet]["areas"][area]
        base_npcs = list(a_info.get("npcs", []))
        if sub_area:
            if sub_area.startswith("My "):
                return []
            sub_list = [n for n, d in NPCS_DB.items() if d.get("sub_area") == sub_area or d.get("bath_sub_area") == sub_area]
            if "Apartment Complex" in sub_area:
                sub_list.append("Apartment Lobby Clerk")
            if "Neighborhood" in sub_area:
                sub_list.append("Real Estate Broker")
            return sub_list + [n for n in base_npcs if not NPCS_DB.get(n, {}).get("hostile")][:1]
        return [n for n in base_npcs if not NPCS_DB.get(n, {}).get("sub_area") or NPCS_DB.get(n, {}).get("role")=="bathhouse"]

    def _sync_dynamic_tabs(self, char):
        owns_any_home = bool(char.get("owned_properties") or char.get("home_tier"))
        owns_ship = bool(char.get("ship"))
        tab_ids = self.right_nb.tabs()

        def set_tab_visible(tab_widget, visible, tab_text, insert_before=self.tab_party):
            w_path = str(tab_widget)
            currently_present = w_path in tab_ids
            if visible and not currently_present:
                try:
                    self.right_nb.insert(insert_before, tab_widget, text=tab_text)
                except Exception:
                    self.right_nb.add(tab_widget, text=tab_text)
            elif (not visible) and currently_present:
                if str(self.right_nb.select()) == w_path:
                    self.right_nb.select(self.tab_area)
                self.right_nb.forget(tab_widget)

        set_tab_visible(self.tab_ship, owns_ship, "Ship")
        set_tab_visible(self.tab_housing, owns_any_home, "Housing")

        in_apt_complex = bool(char.get("sub_area") and "Apartment Complex" in char.get("sub_area"))
        self.set_packed(self.visit_lock_btn, in_apt_complex, side=tk.LEFT, padx=4)

        if len(self.party_members) > 0:
            self.party_banner.config(text=f"Party Active ({1 + len(self.party_members)} members)")
            self.set_packed(self.party_roster_frame, True, fill=tk.BOTH, expand=True)
        else:
            self.party_banner.config(text="No active party formed. Invite fighters to co-op Sagas or battles!")
            self.set_packed(self.party_roster_frame, False)

    def travel_area(self):
        if not self.can_act():
            return
        c = self.char()
        target_area = self.area_combo.get()
        self.pending_combo.pop("area", None)
        if not target_area:
            return
        p_name = c["planet"]
        if self.is_location_destroyed(p_name, target_area):
            messagebox.showwarning("Location Destroyed", f"{target_area} on {p_name} has been destroyed and is no longer accessible!")
            return

        a_obj = PLANETS[p_name]["areas"][target_area]
        req_saga = a_obj.get("requires_saga")
        if req_saga is not None and c.get("saga_index", 0) < req_saga and target_area not in c.get("completed_sagas", []):
            messagebox.showwarning("Locked Area", "Reach the Cell Saga first to enter the Hyperbolic Time Chamber!")
            return

        if p_name == "Earth" and c["area"] == "Korin Tower" and target_area == "Kami's Lookout":
            has_nimbus = c["equipped"].get("mount") == "nimbus_cloud"
            if not has_nimbus:
                if messagebox.askyesno("Climb Korin Tower", "Climb Korin Tower by hand (-25 Fatigue)?"):
                    c["sleep"] = max(0, c["sleep"] - 25)
                else:
                    return

        c["sleep"] = max(0, float(c.get("sleep",100)) - 1.5)
        c["area"] = target_area
        c["sub_area"] = None
        self.is_training = False
        self.save_state()
        self.push_client_state()
        self.refresh_all()
        self.log(f"Arrived at {target_area} on {p_name}. The journey cost 1.5 Fatigue.")

        if p_name == "Namek" and c.get("alive", True):
            sight_enemies = [n for n in a_obj.get("npcs", []) if "Frieza" in n and NPCS_DB.get(n, {}).get("hostile")]
            if sight_enemies and random.random() < 0.65:
                ambusher = sight_enemies[0]
                self.log(f"AMBUSH ON SIGHT! {ambusher} spots you and attacks immediately!")
                self.start_combat([{"name": ambusher, "pl": NPCS_DB[ambusher]["pl"], "is_npc": True, "is_monster": False}])

    def toggle_sub_area(self):
        if not self.can_act():
            return
        c = self.char()
        pick = self.subarea_combo.get()
        self.pending_combo.pop("sub_area", None)
        self.is_training = False
        if not pick or pick == "(Main Area)":
            if c.get("bathing_until",0) > time.time():
                c["bathing_until"] = 0.0
                c["bath_house_sub_area"] = None
            c["sub_area"] = None
            self.log(f"Returned to main {c['area']}.")
        else:
            if "Public Bath House" in pick and not (c.get("bathing_until",0) > time.time() and c.get("bath_house_sub_area") == pick):
                messagebox.showinfo("Bath House", "Pay the Bath House Attendant before entering this area.")
                self.refresh_all()
                return
            c["sub_area"] = pick
            if pick.startswith("My "):
                prop = self._is_inside_owned_home(c)
                furn_list = prop.get("furniture", []) if prop else []
                furn_str = ", ".join(furn_list) if furn_list else "No furniture placed yet"
                self.log(f"Entered {pick}. Furnishings visible here: {furn_str}.")
            else:
                self.log(f"Entered sub-area: {pick} ({c['area']}).")
        self.save_state()
        self.push_client_state()
        self.refresh_all()

    def launch_ship(self):
        if not self.can_act():
            return
        c = self.char()
        if not c.get("ship"):
            messagebox.showwarning("No Ship", "You don't own a spaceship yet! Visit a Starship Dealer NPC.")
            return
        dest_planet = self.planet_combo.get()
        self.pending_combo.pop("planet", None)
        if not dest_planet or dest_planet == c["planet"]:
            return
        if PLANETS[dest_planet].get("is_otherworld"):
            messagebox.showerror("Restricted", "Spaceships cannot travel to Otherworld!")
            return
        if self.state.get("planet_destroyed", {}).get(dest_planet, {}).get("destroyed"):
            messagebox.showwarning("Planet Destroyed", f"{dest_planet} has been obliterated and cannot be visited!")
            return
        if c["planet"] == "Otherworld":
            messagebox.showerror("Afterworld", "You are in Otherworld! Resolve your judgment at Check-In Station first.")
            return
        ship = SHIPS[c["ship"]]
        first_valid_area = next(
            (a for a in PLANETS[dest_planet]["areas"].keys() if not self.is_location_destroyed(dest_planet, a)),
            list(PLANETS[dest_planet]["areas"].keys())[0],
        )
        self.is_training = False
        c["travel_until"] = time.time() + ship["travel_sec"]
        c["travel_dest_planet"] = dest_planet
        c["travel_dest_area"] = first_valid_area
        if c.get("alive", True):
            c["hunger"] = max(0, c["hunger"] - 5)
            c["thirst"] = max(0, c["thirst"] - 5)
        self.save_state()
        self.push_client_state()
        self.refresh_all()
        self.log(f"Launched {ship['name']} toward {dest_planet}! Landing in {ship['travel_sec']} seconds (actions locked until touchdown)...")

    def _build_appearance_editor(self, parent, initial, race_getter, gender_getter):
        """Build race-aware RP appearance controls; returns values and a refresh callback."""
        initial = dict(initial or {})
        frame = ttk.LabelFrame(parent, text="APPEARANCE & PHYSICAL FEATURES", padding=8)
        fields = [
            ("hair_style", "Hair Style", ["Short, natural","Long and straight","Long and wavy","Spiky","Messy and tousled","Braided","Ponytail","Bun","Shoulder-length","Shaved" ]),
            ("hair_color", "Hair Color", ["Black","Brown","Blond","Golden blond","White","Silver","Red","Blue","Green","Purple","Pink"]),
            ("height", "Height", ["Petite","Short","Below average","Average","Tall","Very tall","Towering"]),
            ("build", "Build", ["Petite","Slender","Lithe","Athletic","Muscular","Broad and powerful","Lanky","Voluptuous","Stocky"]),
            ("breast_size", "Bust", ["Small","Modest","Average","Full","Voluptuous"]),
            ("skin_color", "Skin Tone", ["Fair","Light","Olive","Tan","Brown","Deep brown","Pale","Green","Teal","Purple","Blue","White","Grey","Pink"]),
            ("eye_color", "Eye Color", ["Black","Brown","Dark brown","Blue","Green","Hazel","Grey","Red","Gold","Violet","White","Greenish-blue"]),
            ("horn_style", "Horn Shape", ["Swept-back","Curved","Crown-like","Short and pointed","Long and tapered","Spiral","Ridged"]),
            ("horn_size", "Horn Size", ["Tiny","Small","Average","Large","Massive"]),
            ("antenna_style", "Antenna Shape", ["Slender","Forked","Curled","Short and rounded","Long and tapered"]),
        ]
        vars_map = {}; widgets = {}; row_widgets = {}
        for idx, (key,label,values) in enumerate(fields):
            row, col = divmod(idx, 2)
            cell = ttk.Frame(frame); cell.grid(row=row, column=col, sticky="ew", padx=4, pady=2)
            ttk.Label(cell, text=label, width=12).pack(side=tk.LEFT)
            _appearance_defaults = {"hair_style":"Short, natural","hair_color":"Black","height":"Average","build":"Athletic","breast_size":"Average","skin_color":"Fair","eye_color":"Brown","horn_style":"Swept-back","horn_size":"Average","antenna_style":"Slender"}
            var = tk.StringVar(value=initial.get(key, _appearance_defaults.get(key, values[0])))
            cb = ttk.Combobox(cell, textvariable=var, values=values, state="readonly", width=17)
            cb.pack(side=tk.LEFT, fill=tk.X, expand=True)
            vars_map[key] = var; widgets[key] = cb; row_widgets[key] = cell
        frame.columnconfigure(0, weight=1); frame.columnconfigure(1, weight=1)
        def refresh_options(*_):
            race = race_getter(); gender = gender_getter()
            saiyan = race in ("Saiyan", "Half-Saiyan")
            arcosian = race in ("Frieza's Race",)
            hairless = race in ("Namekian", "Majin", "Bio-Android") or arcosian
            hair_colors = ["Black","Brown"] if saiyan else ["Black","Brown","Blond","White","Silver","Red","Blue","Green","Purple","Pink"]
            skin = {
                "Saiyan":["Fair","Light","Tan","Brown","Deep brown"], "Half-Saiyan":["Fair","Light","Olive","Tan","Brown"],
                "Namekian":["Green","Pale green","Teal","Olive green"], "Frieza's Race":["White","Pale blue","Purple","Grey","Dark blue"],
                "Majin":["Pink","Pale pink","Grey","White","Purple"], "Bio-Android":["Pale green","Green","Dark green","White","Black"],
                "Android":["Fair","Light","Olive","Tan","Brown","Pale"],
            }.get(race, ["Fair","Light","Olive","Tan","Brown","Deep brown"])
            eyes = {"Saiyan":["Black","Dark brown","Brown"],"Half-Saiyan":["Black","Brown","Blue","Green","Hazel"],"Namekian":["Black","Red","Dark green"],"Frieza's Race":["Red","Black","Blue","Purple"],"Majin":["Black","Red","White","Pink"],"Bio-Android":["Black","Red","Green","Purple"],}.get(race,["Black","Brown","Blue","Green","Hazel","Grey","Red","Gold"])
            for key in ("hair_style","hair_color"):
                widgets[key].configure(state="disabled" if hairless else "readonly")
            widgets["hair_color"]["values"] = hair_colors
            if vars_map["hair_color"].get() not in hair_colors: vars_map["hair_color"].set(hair_colors[0])
            widgets["skin_color"]["values"] = skin
            if vars_map["skin_color"].get() not in skin: vars_map["skin_color"].set(skin[0])
            widgets["eye_color"]["values"] = eyes
            if vars_map["eye_color"].get() not in eyes: vars_map["eye_color"].set(eyes[0])
            for key in ("horn_style","horn_size"):
                widgets[key].configure(state="readonly" if race in ("Frieza's Race",) else "disabled")
            widgets["antenna_style"].configure(state="readonly" if race == "Namekian" else "disabled")
            widgets["breast_size"].configure(state="readonly" if gender == "Female" else "disabled")
        refresh_options()
        return frame, vars_map, refresh_options

    def create_char_dialog(self, must_create=False):
        if len(self.local_character_indices()) >= MAX_CHARS:
            messagebox.showwarning("Roster Full", f"Maximum {MAX_CHARS} characters allowed.")
            return
        creatable_races = [r for r, info in RACES.items() if info.get("can_create_directly", True)]
        win = tk.Toplevel(self.root)
        win.title("Create Fighter — " + GAME_TITLE)
        win.geometry("1100x900")
        win.minsize(980, 680)
        win.configure(bg="#0c101a")
        win.transient(self.root)
        try:
            win.state("zoomed")
        except tk.TclError:
            screen_h = max(700, win.winfo_screenheight() - 70)
            win.geometry(f"1100x{min(900, screen_h)}")
        if must_create: win.protocol("WM_DELETE_WINDOW", lambda: None)

        ttk.Label(win, text="CREATE YOUR FIGHTER", font=("Segoe UI", 20, "bold"), foreground="#fbbf24", padding=(18, 16, 18, 2)).pack(anchor=tk.W)
        ttk.Label(win, text="Define your identity, choose a race, and review its natural strengths before entering the world.", foreground="#94a3b8", padding=(20, 0, 20, 12)).pack(anchor=tk.W)
        body = ttk.Frame(win, padding=(16, 4, 16, 8)); body.pack(fill=tk.BOTH, expand=True)
        left = ttk.LabelFrame(body, text="IDENTITY", padding=14)
        right = ttk.LabelFrame(body, text="RACE PROFILE", padding=14)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(8, 0))

        ttk.Label(left, text="Fighter Name", font=("Segoe UI", 9, "bold")).pack(anchor=tk.W)
        name_e = tk.Entry(left, bg="#182033", fg="#f8fafc", insertbackground="#fbbf24", relief="flat", font=("Segoe UI", 11))
        name_e.insert(0, "Vanguard"); name_e.pack(fill=tk.X, pady=(3, 12), ipady=6)
        ttk.Label(left, text="Gender", font=("Segoe UI", 9, "bold")).pack(anchor=tk.W)
        gender_cb = ttk.Combobox(left, values=RACES["Earthling"]["genders"], state="readonly")
        gender_cb.set("Male"); gender_cb.pack(fill=tk.X, pady=(3, 12))
        ttk.Label(left, text="Personality", font=("Segoe UI", 9, "bold")).pack(anchor=tk.W)
        pers_e = tk.Entry(left, bg="#182033", fg="#f8fafc", insertbackground="#fbbf24", relief="flat", font=("Segoe UI", 10))
        pers_e.insert(0, "determined and honorable"); pers_e.pack(fill=tk.X, pady=(3, 12), ipady=6)
        ttk.Label(left, text="Alignment", font=("Segoe UI", 9, "bold")).pack(anchor=tk.W)
        alignment_cb = ttk.Combobox(left, values=["Good", "Neutral", "Evil"], state="readonly")
        alignment_cb.set("Neutral"); alignment_cb.pack(fill=tk.X, pady=(3, 8))
        birthday_row=ttk.Frame(left); birthday_row.pack(fill=tk.X,pady=(0,8))
        ttk.Label(birthday_row,text="Birthday",font=("Segoe UI",9,"bold")).pack(side=tk.LEFT,padx=(0,6))
        birth_month_cb=ttk.Combobox(birthday_row,values=MONTH_NAMES,state="readonly",width=13);birth_month_cb.set("January");birth_month_cb.pack(side=tk.LEFT,padx=2)
        birth_day_cb=ttk.Combobox(birthday_row,values=[str(x) for x in range(1,31)],state="readonly",width=4);birth_day_cb.set("1");birth_day_cb.pack(side=tk.LEFT,padx=2)
        birth_year_cb=ttk.Combobox(birthday_row,values=[f"Age {year}" for year in range(680,762)],state="readonly",width=9);birth_year_cb.set("Age 743");birth_year_cb.pack(side=tk.LEFT,padx=2)
        ttk.Label(birthday_row,text="(starts at 18)",foreground="#94a3b8").pack(side=tk.LEFT,padx=4)
        appearance_race = {"value":"Earthling"}
        appearance_frame, appearance_vars, refresh_appearance = self._build_appearance_editor(left, {}, lambda: appearance_race["value"], lambda: gender_cb.get())
        appearance_frame.pack(fill=tk.X, pady=(0, 8))
        portrait_path_var=tk.StringVar(value="")
        def pick_creation_portrait():
            chosen=filedialog.askopenfilename(parent=win,filetypes=[("Image Files","*.png *.jpg *.jpeg *.gif")])
            if chosen: portrait_path_var.set(chosen)
        ttk.Button(left,text="Upload Character Portrait...",command=pick_creation_portrait).pack(anchor=tk.W,pady=(0,8))
        ttk.Label(left, text="Biography", font=("Segoe UI", 9, "bold")).pack(anchor=tk.W)
        bio_e = tk.Text(left, height=8, wrap=tk.WORD, bg="#182033", fg="#f8fafc", insertbackground="#fbbf24", relief="flat", font=("Segoe UI", 10), padx=8, pady=8)
        bio_e.insert("1.0", "A martial artist training to surpass their limits."); bio_e.pack(fill=tk.BOTH, expand=True, pady=(3, 0))

        ttk.Label(right, text="Race", font=("Segoe UI", 9, "bold")).pack(anchor=tk.W)
        race_cb = ttk.Combobox(right, values=creatable_races, state="readonly", font=("Segoe UI", 10))
        race_cb.set("Earthling"); race_cb.pack(fill=tk.X, pady=(3, 10))
        race_desc_lbl = ttk.Label(right, text="", wraplength=340, justify=tk.LEFT, foreground="#cbd5e1")
        race_desc_lbl.pack(anchor=tk.W, fill=tk.X, pady=(0, 12))
        racials_box = ttk.LabelFrame(right, text="RACIAL TRAITS", padding=8); racials_box.pack(fill=tk.X, pady=(0, 10))
        racials_lbl = ttk.Label(racials_box, text="", wraplength=330, justify=tk.LEFT, foreground="#38bdf8")
        racials_lbl.pack(anchor=tk.W)
        forms_box = ttk.LabelFrame(right, text="POTENTIAL FORMS", padding=8); forms_box.pack(fill=tk.BOTH, expand=True)
        forms_lbl = ttk.Label(forms_box, text="", wraplength=330, justify=tk.LEFT, foreground="#fbbf24")
        forms_lbl.pack(anchor=tk.W)

        def on_race_pick(_e=None):
            r_key=race_cb.get(); obj=RACES[r_key]
            appearance_race["value"] = r_key
            race_desc_lbl.config(text=obj.get("desc", ""))
            gender_cb["values"]=obj.get("genders", ["Neuter"])
            gender_cb.set(obj.get("genders", ["Neuter"])[0])
            refresh_appearance()
            racials_lbl.config(text="\n".join("• " + x for x in obj.get("racials", [])))
            ToolTip(racials_box, race_mechanics_summary(r_key))
            forms_lbl.config(text="\n".join(f"• {f[0]}  ·  {f[2]:g}x" for f in obj.get("transforms", [])) or "No innate transformations listed.")
        race_cb.bind("<<ComboboxSelected>>", on_race_pick)
        gender_cb.bind("<<ComboboxSelected>>", lambda _e=None: refresh_appearance())
        on_race_pick()

        footer=ttk.Frame(win,padding=16);footer.pack(fill=tk.X)
        ttk.Label(footer,text=f"Character slots: {len(self.local_character_indices())}/{MAX_CHARS}",foreground="#94a3b8").pack(side=tk.LEFT)
        def confirm():
            nm=name_e.get().strip()
            if not nm:
                messagebox.showwarning("Name Required", "Enter a name for your fighter.", parent=win); name_e.focus_set(); return
            rc=race_cb.get(); gd=gender_cb.get(); ps=pers_e.get().strip() or "determined and honorable"
            bg_txt=bio_e.get("1.0",tk.END).strip() or "A martial artist training to surpass their limits."
            for ch in self.state["characters"]: ch["active_controlled"]=False
            ch_new=new_character(nm,rc,gd,ps,bg_txt)
            ch_new["alignment"] = alignment_cb.get() or "Neutral"
            ch_new["age"] = 18.0
            ch_new["birth_month"] = MONTH_NAMES.index(birth_month_cb.get())+1
            ch_new["birth_day"] = int(birth_day_cb.get())
            ch_new["birth_age_year"] = int(birth_year_cb.get().replace("Age ",""))
            ch_new["appearance"] = {k:v.get() for k,v in appearance_vars.items()}
            if portrait_path_var.get(): ch_new["portrait_path"] = portrait_path_var.get()
            p_img=generate_portrait_image(f"char:{nm}:{rc}",os.path.join("portraits",f"char_{len(self.state['characters'])}_{nm}.png"))
            if p_img: ch_new["portrait_path"]=p_img
            self.state["characters"].append(ch_new);self.active_idx=len(self.state["characters"])-1;self.has_created_char=True
            self.save_state();self.push_client_state();win.destroy();self.show_main_menu()
            self.log(f"Created {nm} ({gd}, {rc})!")
        ttk.Button(footer,text="Create Fighter",style="Accent.TButton",command=confirm).pack(side=tk.RIGHT,padx=4)
        ttk.Button(footer,text="Cancel",command=(lambda: None if must_create else win.destroy())).pack(side=tk.RIGHT,padx=4)

    def edit_char_info_dialog(self):
        if not self.has_created_char:
            return
        c = self.char()
        win = tk.Toplevel(self.root)
        win.title(f"Edit Character Information — {c['name']}")
        win.geometry("860x700")
        win.configure(bg="#0c101a")
        win.transient(self.root)
        header=ttk.Label(win,text="CHARACTER PROFILE",font=("Segoe UI",18,"bold"),foreground="#fbbf24",padding=16)
        header.grid(row=0,column=0,columnspan=2,sticky="ew")
        ttk.Label(win,text=f"{c.get('name','Fighter')}  ·  {c.get('race','Unknown')}  ·  Level {c.get('level',1)}",font=("Segoe UI",10,"bold"),foreground="#38bdf8",padding=(16,4,16,12)).grid(row=1,column=0,columnspan=2,sticky="w")
        ttk.Label(win, text="Personality:").grid(row=2, column=0, padx=16, pady=8, sticky=tk.W)
        pers_e = tk.Entry(win, width=34, bg="#182033", fg="#f8fafc", insertbackground="#fbbf24")
        pers_e.insert(0, c.get("personality", ""))
        pers_e.grid(row=2, column=1, padx=16, pady=8, sticky="ew")

        ttk.Label(win, text="Biography:").grid(row=3, column=0, padx=16, pady=8, sticky=tk.W)
        bio_e = tk.Text(win, width=50, height=7, bg="#182033", fg="#f8fafc", insertbackground="#fbbf24", relief="flat", wrap=tk.WORD)
        bio_e.insert("1.0", c.get("bio", ""))
        bio_e.grid(row=3, column=1, padx=16, pady=8, sticky="ew")

        ttk.Label(win, text="Appearance changes are handled by a barber; only your portrait can be changed here.").grid(row=5, column=0, columnspan=2, padx=16, pady=10, sticky=tk.W)
        ttk.Label(win, text=f"Current age: {c.get('age',18):.1f}",foreground="#94a3b8").grid(row=6, column=0, columnspan=2, padx=16, sticky=tk.W)

        def pick_portrait():
            path = filedialog.askopenfilename(filetypes=[("Image Files", "*.png *.jpg *.jpeg *.gif")])
            if path:
                c["portrait_path"] = path
                self.render_portrait(c)
                self.log(f"Updated portrait for {c['name']}.")

        ttk.Button(win, text="Upload Portrait...", command=pick_portrait).grid(row=7, column=0, padx=16, pady=12, sticky="w")

        def save_info():
            c["personality"] = pers_e.get().strip() or c.get("personality", "determined")
            c["bio"] = bio_e.get("1.0",tk.END).strip() or c.get("bio", "")
            self.save_state()
            self.push_client_state()
            self.refresh_all()
            self.log(f"Saved character info for {c['name']}.")
            win.destroy()

        ttk.Button(win, text="Save Changes", style="Accent.TButton", command=save_info).grid(row=7, column=1, padx=16, pady=12, sticky="e")
        win.columnconfigure(1,weight=1)

    def render_portrait(self, char):
        path = char.get("portrait_path") or ""
        try:
            stamp = os.path.getmtime(path) if path and os.path.exists(path) else None
        except OSError:
            stamp = None
        cache_key = (
            path, stamp, char.get("name"), char.get("gender"), char.get("race"),
            char.get("tournament_wins", 0), char.get("npc_kills", 0), char.get("player_kills", 0),
            char.get("personality"),
        )
        if self._portrait_cache == cache_key:
            return
        self._portrait_cache = cache_key

        self.portrait_canvas.delete("all")
        loaded = False
        if path and os.path.exists(path):
            try:
                if HAS_PIL:
                    img = Image.open(path).resize((100, 100))
                    self.portrait_img = ImageTk.PhotoImage(img)
                else:
                    raw = tk.PhotoImage(file=path)
                    w = max(1, raw.width() // 100)
                    h = max(1, raw.height() // 100)
                    self.portrait_img = raw.subsample(max(1, max(w, h)))
                self.portrait_canvas.create_image(52, 52, image=self.portrait_img)
                loaded = True
            except Exception:
                loaded = False
        if not loaded:
            initials = "".join(p[0].upper() for p in char["name"].split()[:2]) or "DB"
            self.portrait_canvas.create_oval(14, 14, 90, 90, fill="#26304d", outline="#f59e0b", width=2)
            self.portrait_canvas.create_text(52, 52, text=initials, fill="#fbbf24", font=("Segoe UI", 20, "bold"))

        p_name = os.path.basename(path) if path else "Default Emblem"
        self.portrait_meta.config(
            text=(
                f"Fighter: {char['name']} ({char.get('gender', 'Neuter')})\n"
                f"Race: {char['race']} | Tournament Wins: {char.get('tournament_wins', 0)}\n"
                f"NPC Kills: {char.get('npc_kills', 0)} | Player Kills: {char.get('player_kills', 0)}\n"
                f"Personality: {char.get('personality', 'determined')} ({p_name})"
            )
        )

    def _open_info_card(self, title, header_lines, body_text, portrait_path=""):
        win = tk.Toplevel(self.root)
        win.title(f"Information — {title}")
        win.geometry("680x560")
        win.configure(bg="#141b2b")

        top_f = ttk.Frame(win, padding=10)
        top_f.pack(fill=tk.X)

        cvs = tk.Canvas(top_f, width=112, height=112, bg="#090d16", highlightthickness=2, highlightbackground="#f59e0b")
        cvs.pack(side=tk.LEFT, padx=(0, 12))
        loaded = False
        if portrait_path and os.path.exists(portrait_path):
            try:
                if HAS_PIL:
                    im = Image.open(portrait_path).resize((108, 108))
                    self.info_modal_img = ImageTk.PhotoImage(im)
                else:
                    raw = tk.PhotoImage(file=portrait_path)
                    self.info_modal_img = raw.subsample(max(1, max(raw.width() // 108, raw.height() // 108)))
                cvs.create_image(56, 56, image=self.info_modal_img)
                loaded = True
            except Exception:
                loaded = False
        if not loaded:
            init = "".join(w[0].upper() for w in title.split()[:2]) or "DB"
            cvs.create_oval(16, 16, 96, 96, fill="#26304d", outline="#f59e0b", width=2)
            cvs.create_text(56, 56, text=init, fill="#fbbf24", font=("Segoe UI", 20, "bold"))

        ttk.Label(top_f, text=header_lines, font=("Segoe UI", 10, "bold"), foreground="#f8fafc", justify=tk.LEFT).pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        txt = tk.Text(win, height=10, wrap=tk.WORD, bg="#090d16", fg="#e2e8f0", font=("Consolas", 9), padx=8, pady=8)
        txt.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 8))
        txt.insert(tk.END, body_text)
        color_map = {"black":"#a1a1aa","brown":"#b77945","dark brown":"#8b5e3c","blond":"#f5d76e","golden":"#fbbf24","white":"#f8fafc","silver":"#cbd5e1","red":"#f87171","crimson":"#dc2626","blue":"#60a5fa","green":"#4ade80","purple":"#c084fc","pink":"#f9a8d4","grey":"#9ca3af","gray":"#9ca3af","hazel":"#b8a15a","teal":"#2dd4bf","olive":"#a3a34b","orange":"#fb923c","yellow":"#fde047","ivory":"#f8fafc","beige":"#d6c4a1","pale green":"#86efac","dark green":"#166534","pale blue":"#93c5fd","dark blue":"#1d4ed8"}
        for word, color in color_map.items():
            start = "1.0"
            while True:
                pos = txt.search(word, start, stopindex=tk.END, nocase=True)
                if not pos: break
                end = f"{pos}+{len(word)}c"
                tag = f"color_{word.replace(' ','_')}"
                txt.tag_configure(tag, foreground=color, font=("Consolas",9,"bold"))
                txt.tag_add(tag, pos, end)
                start = end
        txt.configure(state=tk.DISABLED)

        ttk.Button(win, text="Close", command=win.destroy).pack(pady=(0, 8))

    def view_npc_info(self, npc_name):
        nd = NPCS_DB.get(npc_name, {})
        c = self.char()
        p_img = generate_portrait_image(f"npc:{npc_name}", os.path.join("portraits", f"npc_{npc_name.replace(' ', '_')}.png"))
        pl_line = self._sense_only_pl_text_for_npc(c, nd.get("pl", 100))
        display_name = re.sub(r"\s*\(PL:?\s*[\d,]+\)", "", npc_name, flags=re.I).strip()
        hdr = f"Name: {display_name}\nRole: {nd.get('role', 'citizen').title()} | Hostile: {'Yes' if nd.get('hostile') else 'No'}\n{pl_line}"
        body = f"Description:\n{nd.get('desc') or nd.get('greeting', 'An inhabitant of the universe.')}"
        self._open_info_card(display_name, hdr, body, p_img)

    def _character_appearance_description(self, ch):
        a = ch.get("appearance", {}) or {}
        race = ch.get("race", "fighter")
        name = ch.get("name", "They")
        form = ch.get("active_transform") or ""
        is_ssj = form.startswith("Super Saiyan")
        is_oozaru = form == "Great Ape (Oozaru)"
        eye = a.get("eye_color", "brown")
        if is_ssj: eye = "greenish-blue"
        elif is_oozaru: eye = "red"
        sentences = [f"{name} has {eye} eyes."]
        arcosian = race in ("Frieza's Race",)
        hairless = race in ("Namekian", "Majin", "Bio-Android") or arcosian or is_oozaru
        if not hairless:
            hair_style = a.get("hair_style", "short, natural").lower()
            hair_color = a.get("hair_color", "black").lower()
            if is_ssj:
                if form == "Super Saiyan 3":
                    hair_style = "long, flowing"
                elif form == "Super Saiyan Third Grade":
                    hair_style = "massively flared and sharply upswept"
                elif form == "Super Saiyan Second Grade":
                    hair_style = "thick, sharply upswept"
                else:
                    hair_style = "wild, sharply upswept"
                hair_color = "golden blond"
            sentences.append(f"{hair_style.capitalize()} {hair_color} hair frames their face and moves with their every motion.")
        elif is_oozaru:
            sentences.append("Their body has expanded into a colossal Great Ape form, covered in thick brown fur, with powerful jaws and enormous fangs.")
        elif race == "Namekian":
            antenna = a.get("antenna_style", "slender").lower()
            sentences.append(f"A pair of {antenna} antennae rise from the crown of their head.")
        elif arcosian:
            horn_size = a.get("horn_size", "small").lower()
            horn_style = a.get("horn_style", "swept-back").lower()
            sentences.append(f"{horn_size.capitalize()} {horn_style} horns frame their head, giving their silhouette a distinctly alien profile.")
        skin = a.get("skin_color", "natural").lower()
        build = a.get("build", "athletic").lower()
        height = a.get("height", "average").lower()
        if is_oozaru:
            skin_sentence = "Their body is hidden beneath a dense coat of brown fur."
            build, height = "massive and powerfully built", "towering"
        else:
            skin_sentence = f"Their skin is {skin}."
        if form == "Super Saiyan Second Grade":
            build = "broad and heavily muscled"
        elif form == "Super Saiyan Third Grade":
            build = "enormously muscular, with exaggerated mass"
        elif form == "Great Namekian (Giant)":
            build, height = "colossal and powerful", "towering"
        sentences.append(f"{skin_sentence} Their stature is {height}, and their build is {build}.")
        if ch.get("gender") == "Female" and not is_oozaru:
            _bust = a.get("breast_size", "average").lower()
            _article = "an" if _bust[:1] in "aeiou" else "a"
            sentences.append(f"Their figure is further defined by {_article} {_bust} bust.")
        if is_ssj:
            if form == "Super Saiyan 2": sentences.append("Fine arcs of blue-white electricity crackle around their golden aura.")
            elif form == "Super Saiyan 3": sentences.append("Their brow is smooth of eyebrows, while their immense golden mane streams far down their back.")
            elif form == "Super Saiyan Third Grade": sentences.append("Their enlarged musculature is immense, though the added mass makes their movements visibly heavier.")
            elif form == "Super Saiyan Full Power": sentences.append("The golden aura is calm and tightly controlled, as though the transformation has become second nature.")
        elif form.startswith("Kaioken"):
            sentences.append("A fierce crimson aura burns around them, pulsing with the strain of the Kaioken technique.")
        elif form == "Super Namekian":
            sentences.append("A dense green aura gathers close to their body, carrying the pressure of awakened Namekian power.")
        elif form == "Great Namekian (Giant)":
            sentences.append("Their enlarged form towers over those nearby, making every movement seem immense.")
        elif form in ("Second Form", "Third Form", "True Form", "100% Full Power"):
            form_descriptions = {
                "Second Form":"Their body has lengthened into a taller, more heavily armored form, with prominent horns and a commanding silhouette.",
                "Third Form":"Their frame has compressed into a sleek, streamlined shape, with a sharper, more predatory profile.",
                "True Form":"Their body has settled into a smooth, compact final form, its pale armor-like hide marked by vivid purple plates.",
                "100% Full Power":"Their muscles swell dramatically, filling out the final form with overwhelming physical mass.",
            }
            sentences.append(form_descriptions[form])
        elif form in ("Overclock Mode", "Hyper Drive", "Super Overdrive"):
            sentences.append(f"The {form} transformation sends a bright energy glow through their mechanical systems, and their eyes shine with concentrated power.")
        elif form in ("Imperfect Form", "Semi-Perfect Form", "Perfect Form", "Super Perfect Form"):
            form_descriptions = {
                "Imperfect Form":"Their bio-engineered carapace and segmented tail give them an unfinished, insect-like silhouette.",
                "Semi-Perfect Form":"Their frame has grown more imposing, with heavier armor-like plating and a more developed crest.",
                "Perfect Form":"Their body has become sleek and symmetrical, with polished bio-armor and a refined, predatory profile.",
                "Super Perfect Form":"Their perfected form radiates unstable power, with sharp arcs of energy flickering across its surface.",
            }
            sentences.append(form_descriptions[form])
        elif form in ("Evil / Super Majin", "Kid / Pure Majin"):
            sentences.append("Their soft, pliable form has shifted into a more volatile Majin state, and their aura ripples with unpredictable energy.")
        elif form:
            sentences.append(f"A distinct {form.lower()} aura surrounds them, marking the transformation's heightened state of power.")
        scent = ch.get("bath_scent", "")
        if scent and time.time() < ch.get("bath_scent_until", 0):
            sentences.append(f"A lingering fragrance of {scent} follows them, a trace of a recent bath.")
        hygiene = float(ch.get("hygiene", 100))
        if hygiene >= 85:
            sentences.append("They are impeccably clean, with a fresh, well-kept appearance.")
        elif hygiene >= 65:
            sentences.append("A little exertion shows, though they remain reasonably presentable.")
        elif hygiene >= 40:
            sentences.append("Sweat and dust have begun to cling to their skin and clothing.")
        elif hygiene >= 15:
            sentences.append("They look distinctly grimy; sweat, dirt, and the smell of hard exertion are difficult to miss.")
        else:
            sentences.append("They are thoroughly filthy, caked in grime and sweat, with a powerful stale odor.")
        return " ".join(sentences)

    def _clothing_description(self, ch):
        eq = ch.get("equipped", {}) or {}
        pieces = []
        def item_name(slot):
            key=eq.get(slot)
            return ITEMS_DB.get(key,{}).get("name") if key else None
        torso=item_name("armor_torso")
        head=item_name("armor_head")
        hands=item_name("armor_hands")
        feet=item_name("armor_feet")
        if torso: pieces.append(f"{torso} over their torso")
        elif item_name("bra"): pieces.append(f"{item_name('bra')} over their upper body")
        if item_name("underwear") and not torso: pieces.append(f"{item_name('underwear')} over their lower body")
        if head: pieces.append(f"{head} over their head")
        if hands: pieces.append(f"{hands} over their hands and forearms")
        if feet: pieces.append(f"{feet} over their feet")
        if not pieces:
            return "They are wearing no clothing or armor."
        return "They are wearing " + ", with ".join(pieces) + "."

    def view_char_info(self, target_ch):
        viewer = self.char()
        state_str = "Alive" if target_ch.get("alive", True) else "Deceased"
        if not target_ch.get("active_controlled", True):
            state_str += " (Asleep)"
        pl_line = self._visible_pl_text_for_char(viewer, target_ch)
        hdr = (
            f"Name: {target_ch['name']} ({target_ch.get('gender', 'Neuter')})\n"
            f"Race: {target_ch['race']} | Age: {target_ch['age']:.1f} | Status: {state_str}\n"
            f"Alignment: {target_ch.get('alignment', 'Neutral')}\n"
            f"{pl_line} | Tournament Wins: {target_ch.get('tournament_wins', 0)}\n"
            f"NPC Kills: {target_ch.get('npc_kills', 0)} | Player Kills: {target_ch.get('player_kills', 0)}"
        )
        _injury_detail=[]
        for _part,_injuries in target_ch.get("injury_map",{}).items():
            for _inj in _injuries: _injury_detail.append(f"{_part}: {_inj.get('type','Injury')} ({_inj.get('days_remaining',0)} in-game days remaining)")
        body = (
            f"Personality: {target_ch.get('personality', 'determined')}\n"
            f"Biography: {target_ch.get('bio', '')}\n"
            f"Location: {target_ch.get('sub_area') or target_ch['area']}, {target_ch['planet']}\n"
            f"Injuries: {', '.join(_injury_detail) or ', '.join(target_ch.get('injuries') or []) or 'None'}\n\nAppearance: {self._character_appearance_description(target_ch)}\n\nAttire: {self._clothing_description(target_ch)}"
        )
        self._open_info_card(target_ch["name"], hdr, body, target_ch.get("portrait_path", ""))

    def _has_scouter(self, char):
        sc_key = char.get("equipped", {}).get("scouter")
        return bool(sc_key and sc_key in ITEMS_DB)

    def _sense_only_pl_text_for_npc(self, viewer, raw_pl):
        if "Sense" in viewer.get("skills", []):
            v_pl = compute_pl(viewer, ignore_suppression=True)
            diff = raw_pl - v_pl
            sense_m = viewer.get("skill_mastery", {}).get("Sense", 10)
            if diff > 0:
                pct = int(round((diff / max(1, v_pl)) * 100))
                if sense_m >= 50:
                    return f"Sense: STRONGER than you (approx +{diff:,} / +{pct}% PL)"
                return "Sense: STRONGER than you"
            return "Sense: WEAKER than you"
        return "PL: Unknown (Scan manually with equipped Scouter or learn Sense)"

    def _visible_pl_text_for_char(self, viewer, target):
        if viewer is target:
            return f"PL: {compute_pl(target, ignore_suppression=True):,}"
        if "Sense" in viewer.get("skills", []):
            v_sense = viewer.get("skill_mastery", {}).get("Sense", 10)
            t_sup = target.get("skill_mastery", {}).get("Suppress", 10)
            t_pl = compute_pl(target, ignore_suppression=False)
            v_pl = compute_pl(viewer, ignore_suppression=True)
            masked_note = ""
            if target.get("suppressed_active"):
                if v_sense > t_sup + 15:
                    t_pl = compute_pl(target, ignore_suppression=True)
                    masked_note = " [Sense pierced Suppression!]"
                elif v_sense >= 35:
                    masked_note = " [Target is suppressing ki]"
            diff = t_pl - v_pl
            if diff > 0:
                return f"Sense: STRONGER than you (+{diff:,} diff){masked_note}"
            return f"Sense: WEAKER than you{masked_note}"
        return "PL: Hidden (Scan manually with Scouter or learn Sense)"

    def toggle_suppress_mode(self):
        if not self.can_act():
            return
        c = self.char()
        if "Suppress" not in c.get("skills", []):
            messagebox.showinfo("Suppress Not Learned", "Learn 'Suppress' from a Master first.")
            return
        c["suppressed_active"] = not c.get("suppressed_active", False)
        self.save_state()
        self.push_client_state()
        self.refresh_all()
        self.log(f"{c['name']} {'activated' if c['suppressed_active'] else 'released'} Ki Suppression.")

    def advance_skill_mastery(self, char, skill_name, succeeded=True):
        if not skill_name:
            return 0
        m_map = char.setdefault("skill_mastery", {})
        cur = m_map.get(skill_name, 1)
        if cur >= 100:
            return 100
        nxt = min(100, cur + 2)
        m_map[skill_name] = nxt
        return nxt

    def advance_transform_mastery(self, char, tf_name, amount):
        if not tf_name:
            return 0
        tm = char.setdefault("transform_mastery", {})
        cur = tm.get(tf_name, 0)
        nxt = min(100, cur + amount)
        tm[tf_name] = nxt
        return nxt

    def _area_has_bed(self, char):
        p_name = char["planet"]
        a_name = char["area"]
        sub_a = char.get("sub_area") or ""
        if sub_a.startswith("My "):
            prop = self._is_inside_owned_home(char)
            if prop:
                for fname in prop.get("furniture", []):
                    for item in ITEMS_DB.values():
                        if item.get("name") == fname and item.get("has_bed"):
                            return True
            return False
        if not sub_a and PLANETS[p_name]["areas"][a_name].get("has_bed"):
            return True
        return False

    def _get_effective_training_gravity(self, char):
        p_name = char["planet"]
        a_name = char["area"]
        p_grav = PLANETS[p_name]["gravity"]
        eff_g = p_grav
        if a_name in ("Hyperbolic Time Chamber", "King Kai's Planet"):
            eff_g = max(eff_g, 10.0)
        prop = self._is_inside_owned_home(char)
        if prop and prop.get("gravitron"):
            eff_g = max(eff_g, float(prop.get("gravity_setting", prop["gravitron"])) if prop.get("gravity_enabled", True) else 1.0)
        if char.get("ship_gravitron") and char.get("ship_gravity_enabled",False):
            eff_g = max(eff_g, float(char.get("ship_gravity_setting",char["ship_gravitron"])))
        return eff_g

    def _is_training_spot(self, char):
        p_name = char["planet"]
        a_name = char["area"]
        sub_a = char.get("sub_area") or ""
        a_info = PLANETS[p_name]["areas"][a_name]
        if a_info.get("can_train"):
            return True
        if "Training" in sub_a or "Meditation" in sub_a or "Dojo" in sub_a:
            return True
        prop = self._is_inside_owned_home(char)
        if prop and prop.get("gravitron") and prop.get("gravity_enabled", True):
            return True
        if char.get("ship_gravitron") and char.get("ship_gravity_enabled",False):
            return True
        return False

    def set_combo_choices(self, key, combo, choices, preferred, by_index=False):
        choices = list(choices)
        if list(combo["values"]) != choices:
            combo["values"] = choices

        if by_index:
            if combo.current() != preferred:
                combo.current(preferred)
            return

        pending = self.pending_combo.get(key)
        if pending is not None:
            if pending in choices:
                if combo.get() != pending:
                    combo.set(pending)
                return
            self.pending_combo.pop(key, None)

        if preferred is None:
            preferred = choices[0] if choices else ""
        if combo.get() != preferred:
            combo.set(preferred)

    def _on_combo_pick(self, key, combo):
        pick = combo.get()
        if pick:
            self.pending_combo[key] = pick

    def set_readonly_text(self, widget, content):
        body = content[:-1] if content.endswith("\n") else content
        if widget.get("1.0", "end-1c") == body:
            return
        first_line = widget.yview()[0]
        widget.configure(state=tk.NORMAL)
        widget.delete("1.0", tk.END)
        widget.insert(tk.END, content)
        widget.configure(state=tk.DISABLED)
        widget.yview_moveto(first_line)

    def set_packed(self, widget, show, **pack_opts):
        managed = bool(widget.winfo_manager())
        if show and not managed:
            widget.pack(**pack_opts)
        elif not show and managed:
            widget.pack_forget()

    def set_listbox_lines(self, widget, lines):
        lines = list(lines)
        if list(widget.get(0, tk.END)) == lines:
            return
        keep = [widget.get(i) for i in widget.curselection()]
        widget.delete(0, tk.END)
        for line in lines:
            widget.insert(tk.END, line)
        for i, line in enumerate(lines):
            if line in keep:
                widget.selection_set(i)

    def _count_player_db_set(self, char, db_set):
        inv = char.get("inventory", {})
        return sum(1 for star in range(1, 8) if inv.get(f"{db_set}_db_{star}", 0) > 0)

    def refresh_all(self):
        if not self.has_created_char or not self.state["characters"]:
            return
        c = self.char()
        ensure_char_defaults(c)
        if self.net_role == "host" and "host" in self.net_players and c.get("player_uid") == self.state.get("player_uid"):
            c["owner_session_id"] = "host"
            self.net_players["host"]["name"] = c["name"]
            self.net_players["host"]["character_name"] = c["name"]
        self._sync_dynamic_tabs(c)
        now = time.time()
        _clock_planet = "King Kai's Planet" if c.get("planet")=="Otherworld" and c.get("area")=="King Kai's Planet" else c.get("planet","Earth")
        _cal = world_calendar(self.state, _clock_planet, now)
        _clock_text = f"{_cal['phase']}  {_cal['hour']:02d}:{_cal['minute']:02d}  |  {_cal['month']} {_cal['day']}, Age {_cal['age_year']}"
        _is_birthday = int(c.get("birth_month",1)) == _cal["month_num"] and int(c.get("birth_day",1)) == _cal["day"]
        self.clock_lbl.config(text=("★ " if _is_birthday else "") + _clock_text, foreground="#22c55e" if _is_birthday else {"Morning":"#fbbf24","Noon":"#f59e0b","Afternoon":"#fb923c","Evening":"#c084fc","Dusk":"#818cf8","Night":"#60a5fa"}.get(_cal["phase"],"#fbbf24"))
        _palettes={"Morning":("#171a25","#c18a42"),"Noon":("#1b1b24","#e3a52f"),"Afternoon":("#211a25","#d97736"),"Evening":("#201a2c","#b18be0"),"Dusk":("#151d32","#818cf8"),"Night":("#0c101a","#60a5fa")}
        _bg,_accent=_palettes.get(_cal["phase"],("#0c101a","#f59e0b"))
        _style=ttk.Style(self.root)
        try:
            self.root.configure(bg=_bg)
        except tk.TclError:
            pass
        _style.configure(".",background=_bg,foreground="#f8fafc")
        _style.configure("TFrame",background=_bg)
        _style.configure("TLabel",background=_bg)
        _style.configure("TLabelframe.Label",foreground=_accent)
        _style.configure("Accent.TButton",background=_accent,foreground="#0b1020")
        _style.map("Accent.TButton",background=[("active",_accent),("pressed",_accent)])
        _style.configure("TButton",background=_bg,foreground="#f8fafc")
        _style.map("TButton",background=[("active",_accent),("pressed",_accent)])
        _style.configure("TCombobox",fieldbackground=_bg,background=_bg,foreground="#f8fafc")
        _style.configure("Treeview",background=_bg,fieldbackground=_bg,foreground="#f8fafc")
        _style.configure("TNotebook.Tab",background=_bg,foreground="#f8fafc")
        _style.configure("Card.TFrame",background=_bg)
        _style.configure("Card.TLabel",background=_bg)
        _style.configure("TLabelframe",background=_bg)
        _style.configure("TNotebook",background=_bg)
        _last_birthday_key=f"{_cal['age_year']}-{_cal['month_num']}-{_cal['day']}"
        if _is_birthday and c.get("last_birthday_key") != _last_birthday_key:
            c["last_birthday_key"]=_last_birthday_key
            c["age"]=float(c.get("age",18))+float(RACES.get(c.get("race"),{}).get("aging_rate",1.0))
            self.log(f"Birthday: {c['name']} is now {c['age']:.1f} years old.")

        labels = []
        for idx, ch in enumerate(self.state["characters"]):
            mark = " [DEAD]" if not ch.get("alive", True) else (" [ASLEEP]" if idx != self.active_idx else "")
            labels.append(f"{idx+1}. {ch['name']} ({ch['race']}){mark}")
        self.set_combo_choices("char", self.char_combo, labels, self.active_idx, by_index=True)

        pl = compute_pl(c, ignore_suppression=True)
        alive = c.get("alive", True)
        status = "ALIVE" if alive else "DECEASED"
        self.hud_lbl.config(
            text=f"{c['name']} | {c['race']} | PL: {pl:,} | Age: {c['age']:.1f}y | Zeni: {c['zeni']:,} | {status} | Injuries: {sum(len(v) for v in c.get('injury_map',{}).values())}"
        )

        m_hp = get_max_hp(c)
        m_ki = get_max_ki(c)
        m_st = get_max_stamina(c)
        self.hp_hud_bar["maximum"] = m_hp
        self.hp_hud_bar["value"] = c["hp"]
        self.hp_hud_lbl.config(text=f"{int(round(100 * c['hp'] / max(1, m_hp)))}%")

        self.ki_hud_bar["maximum"] = m_ki
        self.ki_hud_bar["value"] = c["ki_pool"]
        self.ki_hud_lbl.config(text=f"{int(round(100 * c['ki_pool'] / max(1, m_ki)))}%")

        self.stam_hud_bar["maximum"] = m_st
        self.stam_hud_bar["value"] = c["stamina_pool"]
        self.stam_hud_lbl.config(text=f"{int(round(100 * c['stamina_pool'] / max(1, m_st)))}%")
        _xp_need=max(1,int(c.get("level",1))*100)
        _xp_now=max(0,int(c.get("xp",0)))
        self.xp_hud_bar["maximum"]=_xp_need
        self.xp_hud_bar["value"]=_xp_now
        self.xp_hud_lbl.config(text=f"{_xp_now:,}/{_xp_need:,}")

        if not alive:
            self.hunger_bar["value"] = 0
            self.thirst_bar["value"] = 0
            self.sleep_bar["value"] = 0
            self.hunger_lbl.config(text="N/A")
            self.thirst_lbl.config(text="N/A")
            self.sleep_lbl.config(text="N/A")
            self.hygiene_bar["value"] = c.get("hygiene", 100)
            self.hygiene_lbl.config(text=f"{int(c.get('hygiene',100))}%")
        else:
            self.hunger_bar["value"] = c["hunger"]
            self.thirst_bar["value"] = c["thirst"]
            self.sleep_bar["value"] = c["sleep"]
            self.hunger_lbl.config(text=f"{int(c['hunger'])}%")
            self.thirst_lbl.config(text=f"{int(c['thirst'])}%")
            self.sleep_lbl.config(text=f"{int(c['sleep'])}%")
            self.hygiene_bar["value"] = c.get("hygiene", 100)
            self.hygiene_lbl.config(text=f"{int(c.get('hygiene',100))}%")

        self.net_hud_lbl.config(text=f"{self.net_role.upper()} ({self.online_player_count})")
        if hasattr(self,"disconnect_btn"):
            if self.net_role == "host": self.disconnect_btn.configure(text="Stop Hosting",state="normal")
            elif self.net_role == "client": self.disconnect_btn.configure(text="Disconnect",state="normal")
            else: self.disconnect_btn.configure(text="Disconnect",state="disabled")

        eq_kg = get_equipped_weight_kg(c)
        self.weight_hud_lbl.config(text=f"Weights: {eq_kg:,} kg")

        p_name = c["planet"]
        a_name = c["area"]
        sub_a = c.get("sub_area")
        p_info = PLANETS[p_name]
        a_info = p_info["areas"][a_name]

        if c.get("ship"):
            self.set_packed(self.ship_row, True, fill=tk.X, pady=(5, 0))
            mortal_planets = [k for k, v in PLANETS.items() if not v.get("is_otherworld")]
            self.set_combo_choices("planet", self.planet_combo, mortal_planets, p_name)
            if now < c.get("travel_until", 0.0):
                rem_t = int(math.ceil(c["travel_until"] - now))
                self.transit_lbl.config(text=f"IN FLIGHT -> {c.get('travel_dest_planet')} ({rem_t}s until touchdown)")
                self.launch_ship_btn.state(["disabled"])
            else:
                self.transit_lbl.config(text="")
                self.launch_ship_btn.state(["!disabled"])
        else:
            self.set_packed(self.ship_row, False)

        can_train_here = self._is_training_spot(c)
        if not can_train_here and self.is_training:
            self.is_training = False
        has_npc_trainer = any(NPCS_DB.get(n, {}).get("role") == "trainer" for n in self.get_area_npcs(p_name, a_name, sub_a))

        if self.is_training:
            self.train_btn.config(text="Train: ON (5s)", style="Accent.TButton")
        else:
            self.train_btn.config(text="Train: OFF", style="TButton")
        self.set_packed(self.train_btn, can_train_here, side=tk.LEFT, padx=2)
        if "Suppress" in c.get("skills", []):
            self.suppress_btn.config(text="Suppress: ON" if c.get("suppressed_active") else "Suppress: OFF")
        self.set_packed(self.suppress_btn, "Suppress" in c.get("skills", []), side=tk.LEFT, padx=2)
        self.set_packed(self.destroy_area_btn, pl >= 2000, side=tk.LEFT, padx=2)
        self.set_packed(self.destroy_planet_btn, pl >= 2000, side=tk.LEFT, padx=2)

        has_all_earth_dbs = self._count_player_db_set(c, "earth") == 7
        has_all_namek_dbs = self._count_player_db_set(c, "namek") == 7
        self.set_packed(self.summon_dragon_btn, has_all_earth_dbs or has_all_namek_dbs, side=tk.LEFT, padx=2)

        if self.is_resting:
            self.rest_sleep_btn.config(text="Stop Resting", style="Accent.TButton")
        else:
            self.rest_sleep_btn.config(text="Sleep (Bed)" if self._area_has_bed(c) else "Rest", style="TButton")
        _bath_npcs = [n for n in self.get_area_npcs(p_name, a_name, sub_a) if NPCS_DB.get(n,{}).get("role") == "bathhouse"]
        _home_for_bath = self._is_inside_owned_home(c)
        _has_home_tub = bool(_home_for_bath and any(("Soaking Tub" in str(x) or "Bath Tub" in str(x)) for x in _home_for_bath.get("furniture",[])))
        _in_bath_sub = bool(sub_a and ("Bath House" in str(sub_a) or "Bathhouse" in str(sub_a)))
        self.bath_btn.config(text="Stop Bathing" if c.get("bathing_until",0)>now else "Take A Bath")
        self.set_packed(self.bath_btn, bool((_in_bath_sub and _bath_npcs) or (_has_home_tub and bool(sub_a and str(sub_a).startswith("My ")))), side=tk.LEFT, padx=2)
        _home_chamber=bool(_home_for_bath and any(("Healing Chamber" in str(x) or "healing_chamber" in str(x).lower()) for x in _home_for_bath.get("furniture",[])))
        _facility_chamber=(p_name=="Vegeta" and sub_a=="Vegeta Healing Chamber")
        self.set_packed(self.healing_chamber_btn, bool(_home_chamber or _facility_chamber), side=tk.LEFT, padx=2)
        self.set_packed(self.medical_treatment_btn, bool(_facility_chamber), side=tk.LEFT, padx=2)

        if now < c.get("travel_until", 0.0):
            # Do not place a full-window canvas over the game UI during transit.
            # On some Tk/window-manager combinations it composites as an opaque
            # black surface. Keep the regular game interface visible instead.
            _flight_canvas = getattr(self, "_space_stars", None)
            if _flight_canvas is not None:
                try:
                    _flight_canvas.destroy()
                except Exception:
                    pass
                self._space_stars = None
            self.status_note_lbl.config(text=f"IN SPACEFLIGHT ({int(math.ceil(c['travel_until'] - now))}s)")
        elif now < self.blackout_until:
            self.status_note_lbl.config(text=f"PASSED OUT ({int(math.ceil(self.blackout_until - now))}s)")
        elif self.is_training:
            eff_g = self._get_effective_training_gravity(c)
            self.status_note_lbl.config(text=f"TRAINING ACTIVE ({eff_g:.1f}xG | {eq_kg:,}kg)")
        elif self.is_resting:
            self.status_note_lbl.config(text="SITTING & RESTING")
        elif c.get("bathing_until",0) > now and (c.get("planet"),c.get("area"),c.get("sub_area")) == (c.get("bath_house_planet"),c.get("bath_house_area"),c.get("bath_house_sub_area")):
            self.status_note_lbl.config(text=f"BATHING ({int(c['hygiene'])}% Hygiene)")
        else:
            self.status_note_lbl.config(text="")

        # Clean up any leftover flight layer after landing or returning to normal play.
        if now >= c.get("travel_until", 0.0):
            _flight_canvas = getattr(self, "_space_stars", None)
            if _flight_canvas is not None:
                try:
                    _flight_canvas.destroy()
                except Exception:
                    pass
                self._space_stars = None

        self.render_portrait(c)

        area_key = f"{p_name}:{a_name}"
        a_dmg = self.state["world_damage"].get(area_key, {})
        p_dmg = self.state["planet_destroyed"].get(p_name, {})

        loc_header = f"{p_name} — {a_name}" + (f" [{sub_a}]" if sub_a else "")
        eff_g_here = self._get_effective_training_gravity(c)
        train_tag = "TRAINING SPOT" if can_train_here else str(a_info.get("kind", "AREA")).upper()
        self.loc_title.config(text=f"{loc_header} ({train_tag} | Grav: {eff_g_here:.1f}x)")

        desc = a_info.get("base_desc") or a_info.get("desc") or f"Explore {a_name} on {p_name}."
        prop_here = self._is_inside_owned_home(c)
        if prop_here:
            f_list = prop_here.get("furniture", [])
            g_str = f" | Gravitron: {prop_here['gravitron']}xG" if prop_here.get("gravitron") else ""
            desc = f"Your private {HOUSING_LIMITS.get(prop_here['tier'], {}).get('name', 'Home')} ({prop_here['unit']}){g_str}. Placed Furniture: {', '.join(f_list) if f_list else 'None'}."
        if p_dmg.get("pending_ts") and not p_dmg.get("destroyed"):
            rem = max(0, int(p_dmg["pending_ts"] - now))
            desc += f" [WARNING: {p_dmg['attacker']} charging PLANET DESTRUCTION! {rem}s left!]"
        elif a_dmg.get("pending_ts") and not a_dmg.get("destroyed"):
            rem = max(0, int(a_dmg["pending_ts"] - now))
            desc += f" [WARNING: {a_dmg['attacker']} charging AREA DESTRUCTION! {rem}s left!]"
        self.loc_desc.config(text=desc)

        valid_areas = [a for a in p_info["areas"].keys() if not self.is_location_destroyed(p_name, a)]
        self.set_combo_choices("area", self.area_combo, valid_areas, a_name)

        sub_vals = ["(Main Area)"] + self._get_dynamic_sub_areas(c, p_name, a_name)
        desired_sub = sub_a if sub_a in sub_vals else "(Main Area)"
        self.set_combo_choices("sub_area", self.subarea_combo, sub_vals, desired_sub)

        # Populate spruced-up Area Entities Treeview
        desired_rows = []
        new_meta = {}

        inv_boss = self.state.get("invasion_boss")
        if inv_boss and now < inv_boss.get("expires_at", 0) and inv_boss.get("planet") == p_name and inv_boss.get("area") == a_name and not sub_a:
            rem_inv = self.format_duration(inv_boss["expires_at"] - now)
            iid = "invasion_boss"
            desired_rows.append((iid, ("INVASION BOSS", inv_boss["name"], f"{inv_boss['gender']} {inv_boss['race']} ({rem_inv} left)")))
            new_meta[iid] = {"kind": "invasion_boss", "data": inv_boss}

        # Ground drops are visible only in their exact planet/area/sub-area.
        for _drop in self.state.get("dropped_items", []):
            if _drop.get("planet") == p_name and _drop.get("area") == a_name and _drop.get("sub_area") == sub_a and _drop.get("item_key") in ITEMS_DB:
                _key = _drop["id"]; _item_key = _drop["item_key"]
                _is_db = ITEMS_DB[_item_key].get("category") == "dragonball"
                _qty = max(1, int(_drop.get("quantity", 1)))
                _label = "DROPPED DRAGON BALL" if _is_db else "DROPPED ITEM"
                desired_rows.append((f"dropped:{_key}", (_label, ITEMS_DB[_item_key]["name"], f"Quantity: {_qty} · Dropped by {_drop.get('dropped_by','a fighter')} · Right-click to pick up")))
                new_meta[f"dropped:{_key}"] = {"kind": "dropped_dragonball" if _is_db else "dropped_item", "drop_id": _key, "item_key": _item_key}

        db_set = p_info.get("has_dragonballs")
        if db_set and not sub_a:
            db_obj = self.state.get("dragonballs", {}).get(db_set, {})
            if now >= db_obj.get("spread_until", 0):
                for star_s, db_area in db_obj.get("locations", {}).items():
                    if db_area == a_name:
                        item_k = f"{db_set}_db_{star_s}"
                        iid = f"db:{item_k}"
                        desired_rows.append((iid, ("DRAGON BALL", ITEMS_DB[item_k]["name"], "Gleaming on the ground (Right-click to Pick Up)")))
                        new_meta[iid] = {"kind": "dragonball", "item_key": item_k, "star": star_s, "db_set": db_set}

        for npc_name in self.get_area_npcs(p_name, a_name, sub_a):
            ndata = NPCS_DB.get(npc_name, {})
            dead_key = f"{p_name}:{a_name}:{npc_name}"
            respawn_ts = self.state.get("dead_npcs", {}).get(dead_key, 0)
            iid = f"npc:{npc_name}"
            if respawn_ts > now:
                rem = int(respawn_ts - now)
                desired_rows.append((iid, ("DEFEATED", npc_name, f"Respawns in {rem}s")))
                new_meta[iid] = {"kind": "dead_npc", "name": npc_name}
            else:
                cat_lbl = "MONSTER" if ndata.get("is_monster") else ("HOSTILE NPC" if ndata.get("hostile") else ndata.get("role", "npc").replace("_", " ").upper())
                if "Sense" in c.get("skills", []):
                    v_pl = compute_pl(c, ignore_suppression=True)
                    n_pl = ndata.get("pl", 100)
                    sense_note = "Sense: Stronger" if n_pl > v_pl else "Sense: Weaker"
                else:
                    sense_note = "Right-click to Interact"
                display_npc_name = re.sub(r"\s*\(PL:?\s*[\d,]+\)", "", npc_name, flags=re.I).strip()
                desired_rows.append((iid, (cat_lbl, display_npc_name, sense_note)))
                new_meta[iid] = {"kind": "npc", "name": npc_name, "is_area_hostile": bool(PLANETS[p_name]["areas"].get(a_name, {}).get("is_monster"))}

        for idx, other in enumerate(self.state["characters"]):
            if other["planet"] == p_name and other["area"] == a_name and other.get("sub_area") == sub_a:
                iid = f"char:{idx}:{other['name']}"
                if idx == self.active_idx:
                    desired_rows.append((iid, ("YOU (SELF)", f"{other['name']} ({other['race']})", "Active Fighter")))
                    new_meta[iid] = {"kind": "self", "char": other}
                else:
                    asleep_tag = "Asleep" if not other.get("active_controlled", True) else "Online"
                    desired_rows.append((iid, ("PLAYER", f"{other['name']} ({other['race']})", asleep_tag)))
                    new_meta[iid] = {"kind": "player", "char": other}

        if self.active_battle and self.active_battle.get("planet") == p_name and self.active_battle.get("area") == a_name:
            iid = "active_battle"
            desired_rows.append((iid, ("ACTIVE BATTLE", self.active_battle["title"], "Right-click to Join or Spectate")))
            new_meta[iid] = {"kind": "battle"}

        self.entity_tree_meta = new_meta
        existing_iids = list(self.entity_tree.get_children())
        desired_iids = [r[0] for r in desired_rows]
        if existing_iids != desired_iids:
            for item in existing_iids:
                self.entity_tree.delete(item)
            for iid, vals in desired_rows:
                self.entity_tree.insert("", tk.END, iid=iid, values=vals)
        else:
            for iid, vals in desired_rows:
                if tuple(self.entity_tree.item(iid, "values")) != vals:
                    self.entity_tree.item(iid, values=vals)

        # Inventory list
        desired_inv = []
        self.inv_item_keys = []
        total_items = 0
        for k, qty in sorted(c["inventory"].items(), key=lambda kv: ITEMS_DB.get(kv[0], {}).get("name", kv[0]).lower()):
            if qty > 0 and k in ITEMS_DB:
                it = ITEMS_DB[k]
                equipped = k in c["equipped"].values()
                status = "EQUIPPED" if equipped else it.get("desc", "")
                if it.get("category") == "armor":
                    dur = c.setdefault("armor_durability", {}).get(k, it.get("durability", 100))
                    status = ("EQUIPPED · " if equipped else "") + f"DEF {it.get('armor_defense',0)} · DUR {dur}/{it.get('durability',100)}"
                desired_inv.append((k, it["name"], it.get("category", "item").title(), qty, status))
                self.inv_item_keys.append(k)
                total_items += qty
        existing = set(self.inv_listbox.get_children())
        desired_ids = {x[0] for x in desired_inv}
        for iid in existing - desired_ids:
            self.inv_listbox.delete(iid)
        for k, name, cat, qty, status in desired_inv:
            if self.inv_listbox.exists(k):
                self.inv_listbox.item(k, text=name, values=(cat, qty, status),tags=(item_rarity(ITEMS_DB[k]),))
            else:
                self.inv_listbox.insert("", tk.END, iid=k, text=name, values=(cat, qty, status),tags=(item_rarity(ITEMS_DB[k]),))
        self.inv_count_lbl.config(text=f"{total_items} items across {len(desired_inv)} stacks")

        eq = c["equipped"]
        _armor_summary = " | ".join(f"{_slot.title()}: {ITEMS_DB.get(eq.get('armor_'+_slot), {}).get('name', 'None')}" for _slot in ARMOR_SLOTS)
        _underwear_summary = ""
        _covered = bool(eq.get("armor_torso") or eq.get("armor_legs"))
        if not _covered:
            _underwear_summary = f"Base layers: {ITEMS_DB.get(eq.get('underwear'), {}).get('name', 'None')}"
        if eq.get("bra") and not eq.get("armor_torso"):
            _underwear_summary += (" | " if _underwear_summary else "") + f"Upper base layer: {ITEMS_DB.get(eq.get('bra'), {}).get('name', 'None')}"
        self.equip_summary_lbl.config(
            text=f"Weights: {eq.get('weights') or 'None'} ({eq_kg:,}kg) | Scouter: {eq.get('scouter') or 'None'} | Mount: {eq.get('mount') or 'None'}\nArmor — {_armor_summary}\n{_underwear_summary}"
        )

        # Stats & Forms Tab
        s_eff = get_effective_stats(c)
        _race_name = c.get("race", "Unknown")
        _race_info = RACES.get(_race_name, {})
        _racial_rows = []
        for _trait in _race_info.get("racials", []):
            _tip = racial_trait_tooltip(_race_name, _trait).split("\n", 1)[-1]
            _summary = _tip.split(". ", 1)[0]
            if len(_summary) > 92: _summary = _summary[:89] + "..."
            _racial_rows.append((_trait, _summary))
        _existing_traits = list(self.racial_traits_tree.get_children())
        _desired_traits = [f"racial_{i}" for i in range(len(_racial_rows))]
        if _existing_traits != _desired_traits:
            for _iid in _existing_traits: self.racial_traits_tree.delete(_iid)
            for _i, (_trait, _summary) in enumerate(_racial_rows):
                self.racial_traits_tree.insert("", tk.END, iid=f"racial_{_i}", values=(_trait, _summary))
        else:
            for _i, (_trait, _summary) in enumerate(_racial_rows):
                self.racial_traits_tree.item(f"racial_{_i}", values=(_trait, _summary))
        self.pl_banner_lbl.config(
            text=f"PL: {pl:,} | Lv {c['level']} | Pts: {c['stat_points']} | Form: {c.get('active_transform') or 'Base'} | Wins: {c.get('tournament_wins', 0)}"
        )
        _recommended_weight = max(20, int(round((1000.0 * (max(1,pl) / 3500.0) ** (1.0/2.2)) / 10.0) * 10))
        _recommended_gravity = max(1, int(max(1,pl) / 3500.0) ** (1/2.2)) if False else max(1.0, (max(1,pl) / 3500.0) ** (1.0/2.2))
        self.training_recommendation_lbl.config(text=f"Recommended Weight: {_recommended_weight:,} kg  |  Recommended Gravity: {_recommended_gravity:.1f}xG")
        for st_k, (v_lbl, btn) in self.stat_cards.items():
            v_lbl.config(text=f"{s_eff[st_k]:,}")
            if c["stat_points"] > 0:
                btn.state(["!disabled"])
            else:
                btn.state(["disabled"])

        self.card_lvl_lbl.config(text=f"Level {c['level']}")
        self.card_xp_lbl.config(text=f"{c['xp']:,} / {c['level']*100:,} XP ({get_xp_bonus(c):.2f}x)")
        self.card_age_lbl.config(text=f"{c['age']:.1f} / {RACES[c['race']]['max_age']}y")
        self.card_kills_lbl.config(text=f"NPCs: {c.get('npc_kills', 0)} | Players: {c.get('player_kills', 0)}")
        inj_list = c.get("injuries") or []
        self.card_inj_lbl.config(text="Healthy" if not inj_list else f"{len(inj_list)} Injury(s)", foreground="#34d399" if not inj_list else "#f87171")
        self.card_pool_lbl.config(text=f"HP {int(c['hp'])}/{m_hp} | Ki {int(c['ki_pool'])}/{m_ki} | St {int(c['stamina_pool'])}/{m_st}")
        self._draw_injury_diagram(c.get("gender", "Male"))
        _injury_map = c.get("injury_map", {}) or {}
        _severe_types = {"Broken Bone", "Severed Limb"}
        for _part, _shape_ids in getattr(self, "injury_shape_ids", {}).items():
            _entries = _injury_map.get(_part, []) or []
            _injured = bool(_entries)
            _severe = any(str(x.get("type", "Injury")) in _severe_types or float(x.get("severity", 0) or 0) >= 0.75 for x in _entries)
            _fill = "#7f1d1d" if (_injured and _severe) else "#854d0e" if _injured else "#172554"
            _edge = "#ef4444" if (_injured and _severe) else "#facc15" if _injured else "#7dd3fc"
            for _shape_id in _shape_ids:
                _kind = self.injury_diagram.type(_shape_id)
                if _kind == "line":
                    self.injury_diagram.itemconfig(_shape_id, fill=_edge)
                else:
                    self.injury_diagram.itemconfig(_shape_id, fill=_fill, outline=_edge)
            # Draw visible injury marks over each affected body region.
            self.injury_diagram.delete("injury_overlay")
            _centers = {"Head":(115,33),"Torso":(115,98),"Left Arm":(63,111),"Right Arm":(167,111),"Left Leg":(91,179),"Right Leg":(139,179),"Tail":(115,165)}
            for _part, _injuries in _injury_map.items():
                _cx,_cy = _centers.get(_part,(115,100))
                for _idx,_inj in enumerate(_injuries):
                    _typ=str(_inj.get("type","Injury")).lower()
                    _ox=_cx+((_idx%3)-1)*7; _oy=_cy+((_idx//3)%3)*6
                    if "abrasion" in _typ or "scratch" in _typ:
                        for _j in range(3): self.injury_diagram.create_line(_ox-5+_j*3,_oy-3,_ox-1+_j*3,_oy+3,fill="#ef4444",width=2,tags=("injury_overlay",))
                    elif "laceration" in _typ or "cut" in _typ:
                        self.injury_diagram.create_line(_ox-8,_oy-5,_ox+8,_oy+5,fill="#7f1d1d",width=4,tags=("injury_overlay",))
                        self.injury_diagram.create_line(_ox-7,_oy-5,_ox+7,_oy+5,fill="#f87171",width=1,tags=("injury_overlay",))
                    elif "bruise" in _typ:
                        self.injury_diagram.create_oval(_ox-7,_oy-5,_ox+7,_oy+5,fill="#6d28d9",outline="#a78bfa",width=1,tags=("injury_overlay",))
                    elif "burn" in _typ:
                        self.injury_diagram.create_oval(_ox-6,_oy-6,_ox+6,_oy+6,fill="#7c2d12",outline="#fb923c",width=2,tags=("injury_overlay",))
                    elif "fracture" in _typ or "broken bone" in _typ:
                        self.injury_diagram.create_line(_ox-6,_oy-6,_ox+6,_oy+6,fill="#facc15",width=3,tags=("injury_overlay",))
                    elif "severed" in _typ:
                        self.injury_diagram.create_line(_ox-7,_oy,_ox+7,_oy,fill="#ef4444",width=4,tags=("injury_overlay",))

        desired_skill_rows = []
        for sk in c.get("skills", []):
            sk_info = SKILLS_DB.get(sk, {"kind": "physical", "ki_cost": 0, "stam_cost": 5, "ki_regen": 10})
            m_val = c.get("skill_mastery", {}).get(sk, 1)
            k_type = sk_info.get("kind", "skill").upper()
            if k_type == "PHYSICAL":
                _stam_cost = self._scaled_combat_cost({"max_stam":m_st},"stam",sk_info.get("stam_cost",5))
                _ki_recovery = int(m_ki*(sk_info.get("ki_regen",0)/200.0))
                cost_str = f"-{_stam_cost:,} St | +{_ki_recovery:,} Ki"
            elif k_type == "UTILITY":
                _ki_cost = self._scaled_combat_cost({"max_ki":m_ki},"ki",sk_info.get("ki_cost",10))
                _stam_recovery = max(1,int(m_st*0.06))
                cost_str = f"-{_ki_cost:,} Ki | +{_stam_recovery:,} St"
            else:
                _ki_cost = self._scaled_combat_cost({"max_ki":m_ki},"ki",sk_info.get("ki_cost",10))
                cost_str = f"-{_ki_cost:,} Ki"
            desired_skill_rows.append((sk, (sk, k_type, f"Lv {m_val}/100", cost_str)))

        ex_sk_iids = list(self.skills_mastery_tree.get_children())
        des_sk_iids = [r[0] for r in desired_skill_rows]
        if ex_sk_iids != des_sk_iids:
            for it_id in ex_sk_iids:
                self.skills_mastery_tree.delete(it_id)
            for sk_id, vals in desired_skill_rows:
                self.skills_mastery_tree.insert("", tk.END, iid=sk_id, values=vals)
        else:
            for sk_id, vals in desired_skill_rows:
                if tuple(self.skills_mastery_tree.item(sk_id, "values")) != vals:
                    self.skills_mastery_tree.item(sk_id, values=vals)

        pl_base = compute_pl({**c, "active_transform": None, "power_up_active": False}, ignore_suppression=True)
        unlocked_tfs = ["Base"]
        for t_name, req_pl, mult in RACES.get(c["race"], {}).get("transforms", []):
            if pl_base >= req_pl or c.get("transform_mastery", {}).get(t_name, 0) > 0:
                tm_v = c.get("transform_mastery", {}).get(t_name, 0)
                unlocked_tfs.append(f"{t_name} [{mult}x | M:{tm_v}/100]")
        cur_tf = c.get("active_transform") or "Base"
        match_tf = next((opt for opt in unlocked_tfs if opt.startswith(cur_tf)), "Base")
        self.set_combo_choices("transform", self.tf_combo, unlocked_tfs, match_tf)

        # Ship Tab Text
        if c.get("ship") and c["ship"] in SHIPS:
            sh = SHIPS[c["ship"]]
            grav_txt = f"{c['ship_gravitron']}xG" if c.get("ship_gravitron") else "None Installed"
            ship_body = (
                f"Active Ship: {sh['name']}\n"
                f"Flight Duration: {sh['travel_sec']}s | Speed Multiplier: {sh['speed_mult']}x\n"
                f"Ship Gravitron: {grav_txt}\n"
                f"Current Planet: {c['planet']}\n"
            )
        else:
            ship_body = "No spaceship owned yet. Visit a Starship Dealer NPC in any city to purchase one.\n"
        self.set_readonly_text(self.ship_text, ship_body)

        # Housing Tab Text & Furniture Listbox
        props = c.get("owned_properties", [])
        prop_lines = []
        for pr in props:
            tl = HOUSING_LIMITS.get(pr["tier"], {}).get("name", "Home")
            gv = f" | Gravitron: {pr['gravitron']}xG" if pr.get("gravitron") else ""
            prop_lines.append(f"• {tl} ({pr['unit']}) at {pr['area']}, {pr['planet']} [{len(pr.get('furniture', []))}/{HOUSING_LIMITS.get(pr['tier'], {}).get('max_furniture', 6)} items]{gv}")
        active_prop = self._get_owned_home_in_area(c, p_name, a_name)
        self.set_readonly_text(
            self.housing_text,
            "Owned Homes (Enter via Sub-Area dropdown in their city):\n" + ("\n".join(prop_lines) if prop_lines else "None") + "\n",
        )
        if active_prop:
            self.set_listbox_lines(self.home_furniture_lb, active_prop.get("furniture", []) or ["(No furniture placed in this home)"])
        else:
            self.set_listbox_lines(self.home_furniture_lb, ["(Travel to a city where you own a home to view/remove its furniture)"])

        # Party Tab Text
        if self.party_members:
            party_body = [f"Party Leader: {c['name']} ({c['race']})", "", "Roster:"]
            for pm in self.party_members:
                ch_obj = next((x for x in self.state["characters"] if x["name"] == pm), None)
                loc_s = f"{ch_obj['area']}, {ch_obj['planet']}" if ch_obj else "Online Ally"
                party_body.append(f"  • {pm} — {loc_s}")
            self.set_readonly_text(self.party_text, "\n".join(party_body) + "\n")

        # Players Online Tab Text
        p_lines = [f"Network Mode: {self.net_role.upper()} | Online Count: {self.online_player_count}", ""]
        for idx, ch in enumerate(self.state["characters"]):
            role_tag = "ACTIVE" if idx == self.active_idx else ("ALIVE" if ch.get("alive", True) else "OTHERWORLD")
            loc_str = f"{ch.get('sub_area') or ch['area']}, {ch['planet']}"
            p_lines.append(f"  • {ch['name']} ({ch['race']} Lv.{ch['level']}) [{role_tag}] -> {loc_str}")
        if self.online_player_count > len(self.state["characters"]):
            extra = self.online_player_count - len(self.state["characters"])
            p_lines.append(f"  • {extra} remote multiplayer peer(s) connected via TCP")
        self.set_readonly_text(self.players_text, "\n".join(p_lines) + "\n")

        # World Events Tab
        b_act, b_rem, in_gr, gr_rem, m_act, m_rem, m_phase, inv_act, inv_rem = self.get_event_statuses(now, c.get("planet", "Earth"))
        if b_act:
            b_status_txt = f"STATUS: ACTIVE NOW! (Remaining: {self.format_duration(b_rem)})"
            if in_gr:
                b_status_txt += f"\nEntry Grace Period Open: {self.format_duration(gr_rem)} left (16 slots; remaining filled by AI)."
            else:
                b_status_txt += "\nGrace period ended — matches/results underway."
        else:
            b_status_txt = f"STATUS: SCHEDULED — Next Tournament in {self.format_duration(b_rem)}"
        self.set_packed(self.enter_budokai_btn, b_act, anchor=tk.W)
        self.budokai_lbl.config(text=f"{b_status_txt}\nPrize Pool: 50,000 Zeni & Champion Title")

        if c.get("planet") != "Earth":
            _earth_active, _earth_rem, _earth_phase = self.get_lunar_phase_info(now, "Earth")
            m_status_txt = f"No moon cycle exists on {c.get('planet')}.\nEarth's lunar phase: {_earth_phase}\nEarth's next Full Moon in {self.format_duration(_earth_rem)}."
        elif m_act:
            m_status_txt = f"Phase: {m_phase}\nRemaining: {self.format_duration(m_rem)} — Tailed Saiyans can gaze at the Full Moon!"
        else:
            m_status_txt = f"Current Lunar Phase: {m_phase}\nNext Full Moon in {self.format_duration(m_rem)}"
        self.set_packed(self.moon_btn, m_act, anchor=tk.W)
        self.moon_lbl.config(text=m_status_txt)

        inv_boss = self.state.get("invasion_boss")
        if inv_act and inv_boss:
            rem_ib = self.format_duration(inv_boss["expires_at"] - now)
            inv_txt = (
                f"ACTIVE INVASION: {inv_boss['name']} ({inv_boss['gender']} {inv_boss['race']})\n"
                f"Location: {inv_boss['area']} on {inv_boss['planet']} | Despawns in: {rem_ib}\n"
                f"Loot Drop: {ITEMS_DB.get(inv_boss['drop_item'], {}).get('name', 'Rare Gear')}"
            )
        else:
            inv_txt = f"STATUS: QUIET — Next Galactic Invasion in {self.format_duration(inv_rem)}"
        self.invasion_lbl.config(text=inv_txt)

        _senzu_stock = max(0, min(5, int(self.state.get("korin_senzu_stock", 0))))
        _senzu_next = float(self.state.get("korin_senzu_next_at", now + 1800.0) or (now + 1800.0))
        if _senzu_stock >= 5:
            _senzu_txt = f"Crop full: {_senzu_stock}/5 Senzu Beans ready at Korin’s Tower. Korin will grow another when space is available."
        else:
            _senzu_txt = f"Available: {_senzu_stock}/5 Senzu Beans. Next bean in {self.format_duration(max(0, _senzu_next - now))}. Visit Korin at Korin’s Tower to claim one."
        self.senzu_lbl.config(text=_senzu_txt)

        db_event_lines = []
        for db_set, display in (("earth", "Earth / Shenron"), ("namek", "Namek / Porunga")):
            db_obj = self.state.get("dragonballs", {}).get(db_set, {})
            inactive_until = float(db_obj.get("inactive_until", db_obj.get("spread_until", 0.0)) or 0.0)
            if db_obj.get("pending_scatter") or inactive_until > now:
                db_event_lines.append(f"{display}: DORMANT — scattering and radar detection resume in {self.format_duration(max(0, inactive_until - now))}")
            else:
                found = len(db_obj.get("locations", {}))
                db_event_lines.append(f"{display}: SCATTERED — {found}/7 balls placed across the world and findable")
        self.dragonballs_lbl.config(text="\n".join(db_event_lines))

        champ = self.state.get("budokai_champion", "None Yet")
        self.champ_lbl.config(text=f"Current Champ: {champ} | Your Wins: {c.get('tournament_wins', 0)}")

        # Saga Tab
        active_sid = c.get("active_saga_id", "raditz")
        completed_set = set(c.get("completed_sagas") or [])
        max_unlocked_idx = min(c.get("saga_index", 0), len(STORY_SAGAS) - 1)
        desired_sagas = []
        for idx_s, s_obj in enumerate(STORY_SAGAS):
            _era_ready = world_calendar(self.state, "Earth")["age_year"] >= int(s_obj.get("required_age",761))
            unlocked = ((idx_s <= max_unlocked_idx) or (s_obj["name"] in completed_set)) and _era_ready
            if not _era_ready:
                st_lbl = f"LOCKED — Age {s_obj.get('required_age',761)}"
            elif s_obj["id"] == active_sid:
                st_lbl = "ACTIVE"
            elif s_obj["name"] in completed_set:
                st_lbl = "COMPLETED (Unlocked)"
            elif unlocked:
                st_lbl = "UNLOCKED"
            else:
                st_lbl = "LOCKED"
            desired_sagas.append((s_obj["id"], (s_obj["name"], f"{s_obj['req_area']} ({s_obj['req_planet']})", st_lbl)))

        ex_sg_iids = list(self.saga_tree.get_children())
        des_sg_iids = [r[0] for r in desired_sagas]
        if ex_sg_iids != des_sg_iids:
            for it_id in ex_sg_iids:
                self.saga_tree.delete(it_id)
            for sg_id, vals in desired_sagas:
                self.saga_tree.insert("", tk.END, iid=sg_id, values=vals)
        else:
            for sg_id, vals in desired_sagas:
                if tuple(self.saga_tree.item(sg_id, "values")) != vals:
                    self.saga_tree.item(sg_id, values=vals)

        cur_saga = next((s for s in STORY_SAGAS if s["id"] == active_sid), STORY_SAGAS[0])
        st_idx = min(c.get("saga_stage_index", 0), len(cur_saga["stages"]) - 1)
        next_boss = cur_saga["stages"][st_idx]["name"]
        party_note = f"Party Co-op Ready ({1 + len(self.party_members)} fighters)" if self.party_members else "Solo (Invite party members to co-op)"
        saga_detail = (
            f"Active Saga: {cur_saga['name']} (Stage {st_idx + 1}/{len(cur_saga['stages'])} — Next: {next_boss})\n"
            f"Required Location: {cur_saga['req_area']} on {cur_saga['req_planet']} | Canon Era: Age {cur_saga.get('required_age',761)}\n"
            f"Rewards: {cur_saga['reward_zeni']:,} Zeni & {cur_saga['reward_xp']:,} XP\n"
            f"Co-op Mode: {party_note}\n"
            f"Summary: {cur_saga['desc']}\n"
        )
        self.set_readonly_text(self.saga_detail_text, saga_detail)

    def select_active_saga(self):
        if not self.can_act():
            return
        sel = self.saga_tree.selection()
        if not sel:
            messagebox.showinfo("Select Saga", "Click a Saga in the list first.")
            return
        sid = sel[0]
        c = self.char()
        idx_s = next((i for i, s in enumerate(STORY_SAGAS) if s["id"] == sid), 0)
        s_obj = STORY_SAGAS[idx_s]
        completed_set = set(c.get("completed_sagas") or [])
        max_unlocked = min(c.get("saga_index", 0), len(STORY_SAGAS) - 1)
        if idx_s > max_unlocked and s_obj["name"] not in completed_set:
            messagebox.showwarning("Saga Locked", f"Complete the earlier sagas first before activating {s_obj['name']}!")
            return
        c["active_saga_id"] = sid
        c["saga_stage_index"] = 0
        self.save_state()
        self.push_client_state()
        self.refresh_all()
        self.log(f"Active Saga set to {s_obj['name']}! Travel to {s_obj['req_area']} on {s_obj['req_planet']} to begin.")

    def on_entity_right_click(self, event):
        if not self.has_created_char:
            return
        iid = self.entity_tree.identify_row(event.y)
        if not iid or iid not in self.entity_tree_meta:
            return
        self.entity_tree.selection_set(iid)
        meta = self.entity_tree_meta[iid]
        c = self.char()
        menu = tk.Menu(self.root, tearoff=0, bg="#182033", fg="#f8fafc", activebackground="#f59e0b", activeforeground="#0f172a")

        kind = meta.get("kind", "npc")
        if kind == "battle":
            menu.add_command(label="Join Battle (Fight NPC / Ally with Players)", command=lambda: self.join_active_battle("ally_players"))
            menu.add_command(label="Join Battle (Fight Players / Side with Enemy)", command=lambda: self.join_active_battle("ally_enemies"))
            menu.add_command(label="Join Battle (Free-For-All / Fight Both)", command=lambda: self.join_active_battle("ffa"))
            menu.add_command(label="Open Combat Window", command=self.open_combat_window)
            menu.tk_popup(event.x_root, event.y_root)
            return

        if kind == "dragonball":
            item_k = meta["item_key"]
            menu.add_command(label=f"Pick Up {ITEMS_DB[item_k]['name']}", command=lambda k=item_k, ds=meta["db_set"], st=meta["star"]: self.pickup_dragonball(k, ds, st))
            menu.tk_popup(event.x_root, event.y_root)
            return

        if kind in ("dropped_dragonball", "dropped_item"):
            item_k = meta["item_key"]
            menu.add_command(label=f"Pick Up {ITEMS_DB[item_k]['name']}", command=lambda did=meta["drop_id"]: self.pickup_dropped_item(did))
            menu.tk_popup(event.x_root, event.y_root)
            return

        if kind == "invasion_boss":
            ib = meta["data"]
            menu.add_command(label=f"View Boss Profile ({ib['name']})", command=lambda: self._open_info_card(
                ib["name"],
                f"Invasion Boss: {ib['name']}\nRace: {ib['race']} | Gender: {ib['gender']}",
                f"Hostile Galactic Invader terrorizing {ib['area']} on {ib['planet']}.\nUse an equipped Scouter to read their exact Power Level!"
            ))
            if self._has_scouter(c):
                menu.add_command(label="Scan with Equipped Scouter", command=lambda: self.scan_target(ib["name"], ib["pl"]))
            menu.add_command(label="Challenge Invasion Boss", command=lambda: self.start_combat([{
                "name": ib["name"],
                "pl": ib["pl"],
                "is_npc": True,
                "is_invasion": True,
                "reward_zeni": ib["reward_zeni"],
                "xp": ib["reward_xp"],
                "drop_item": ib["drop_item"],
            }]))
            menu.tk_popup(event.x_root, event.y_root)
            return

        if kind == "self":
            menu.add_command(label="View Information", command=lambda: self.view_char_info(c))
            if self._has_scouter(c):
                menu.add_command(label="Scan Self with Scouter", command=lambda: self.scan_target(c["name"], compute_pl(c, True)))
            menu.tk_popup(event.x_root, event.y_root)
            return

        if kind == "dead_npc":
            npc_name = meta["name"]
            menu.add_command(label="View Information", command=lambda n=npc_name: self.view_npc_info(n))
            menu.add_command(label=f"{npc_name} is currently defeated", state=tk.DISABLED)
            menu.tk_popup(event.x_root, event.y_root)
            return

        if kind == "player":
            other_ch = meta["char"]
            menu.add_command(label="View Information", command=lambda ch=other_ch: self.view_char_info(ch))
            if self._has_scouter(c):
                menu.add_command(label="Scan with Equipped Scouter", command=lambda ch=other_ch: self.scan_target(ch["name"], compute_pl(ch, False), is_player=True, target_char=ch))
            if "Sense" in c.get("skills", []):
                menu.add_command(label="Sense Ki", command=lambda ch=other_ch: self.sense_target_char(ch))
            menu.add_command(label="Invite to Party", command=lambda nm=other_ch["name"]: self._invite_player_by_name(nm))
            menu.add_command(label="Spar (Friendly)", command=lambda ch=other_ch: self.fight_player(ch, lethal=False))
            menu.add_command(label="Fight to the Death", command=lambda ch=other_ch: self.fight_player(ch, lethal=True))
            menu.tk_popup(event.x_root, event.y_root)
            return

        if kind == "npc":
            npc_name = meta["name"]
            menu.add_command(label="View Information", command=lambda n=npc_name: self.view_npc_info(n))
            if npc_name == "Apartment Lobby Clerk":
                menu.add_command(label="Rent / Manage Apartment (20 Units)", command=self.open_apartment_dialog)
                menu.tk_popup(event.x_root, event.y_root)
                return
            if npc_name == "Real Estate Broker":
                menu.add_command(label="Buy House (30,000 Z) / Mansion (120,000 Z)", command=self.open_neighborhood_dialog)
                menu.tk_popup(event.x_root, event.y_root)
                return

            nd = NPCS_DB.get(npc_name, {})
            if self._has_scouter(c):
                menu.add_command(label="Scan with Equipped Scouter", command=lambda n=npc_name: self.scan_target(n, nd.get("pl", 100)))
            if "Sense" in c.get("skills", []):
                menu.add_command(label="Sense Ki", command=lambda n=npc_name: self.sense_target_npc(n))

            role = nd.get("role")
            if role == "vendor":
                menu.add_command(label="Open Shop / Sell Items", command=lambda n=npc_name: self.open_vendor_shop(n))
            elif role == "barber":
                menu.add_command(label="Visit Barber / Change Hairstyle", command=lambda n=npc_name: self.open_barber_dialog(n))
            elif role == "bathhouse":
                menu.add_command(label="Pay 250 Zeni & Enter Bath House", command=lambda n=npc_name: self.enter_bath_house(n))
            elif npc_name == "Healing Chamber Technician":
                menu.add_command(label="Use Healing Chamber", command=self.use_healing_chamber)
                menu.add_command(label="Buy Soap & Shampoo", command=lambda n=npc_name: self.open_vendor_shop(n))
            elif role == "ship_vendor":
                menu.add_command(label="Browse Starships", command=lambda n=npc_name: self.open_ship_shop(n))
                menu.add_command(label="Sell / Browse Items", command=lambda n=npc_name: self.open_vendor_shop(n))
            elif role == "trainer":
                menu.add_command(label="Learn Skills", command=lambda n=npc_name: self.open_trainer_dialog(n))
                if npc_name == "Korin":
                    _available = max(0, min(5, int(self.state.get("korin_senzu_stock", 0))))
                    menu.add_command(label=f"Claim 1 Senzu Bean ({_available} available)" if _available else "Check Senzu Bean Crop (none ready)", command=self.claim_korin_senzu)
                if nd.get("unlock_potential"):
                    menu.add_command(label="Unlock Potential (Guru)", command=self.guru_potential)
            elif role == "judge":
                menu.add_command(label="Request Judgment / Resurrection", command=self.yemma_judge)

            if role == "enemy" or nd.get("hostile") or nd.get("is_monster") or meta.get("is_area_hostile") or npc_name == "Nail":
                menu.add_command(label=f"Attack {npc_name}", command=lambda n=npc_name, data=nd: self.start_combat([{"name": n, "pl": data.get("pl", 100), "is_npc": True, "is_monster": data.get("is_monster", False), "race": data.get("race", ""), "is_invasion_npc": data.get("is_invasion_npc", False)}]))
            menu.tk_popup(event.x_root, event.y_root)

    def _update_korin_senzu_growth(self, now=None):
        """Grow one Senzu Bean every 30 minutes, up to a shared stock of five."""
        now = time.time() if now is None else float(now)
        stock = max(0, min(5, int(self.state.get("korin_senzu_stock", 0))))
        next_at = float(self.state.get("korin_senzu_next_at", now + 1800.0) or (now + 1800.0))
        changed = False
        # If full, pause the crop timer until a bean is claimed; then start a fresh 30m cycle.
        if stock >= 5:
            if next_at <= now:
                self.state["korin_senzu_next_at"] = now + 1800.0
                changed = True
        else:
            while now >= next_at and stock < 5:
                stock += 1
                next_at += 1800.0
                changed = True
            if stock >= 5 and next_at <= now:
                next_at = now + 1800.0
        if changed:
            self.state["korin_senzu_stock"] = stock
            self.state["korin_senzu_next_at"] = next_at
        return changed

    def claim_korin_senzu(self):
        if not self.can_act():
            return
        c = self.char()
        if self.net_role == "client":
            if c.get("planet") == "Earth" and c.get("area") == "Korin Tower":
                self._net_send(self.net_sock, {"type":"claim_korin_senzu"})
            else:
                messagebox.showinfo("Korin’s Crop", "You must be at Korin’s Tower to claim a Senzu Bean.")
            return
        if c.get("planet") != "Earth" or c.get("area") != "Korin Tower":
            messagebox.showinfo("Korin’s Crop", "You must be at Korin’s Tower to claim a Senzu Bean.")
            return
        self._update_korin_senzu_growth(time.time())
        stock = max(0, min(5, int(self.state.get("korin_senzu_stock", 0))))
        if stock <= 0:
            self.log("Korin checks his Senzu crop. No beans are ready yet.")
            messagebox.showinfo("Korin’s Crop", "No Senzu Beans are ready. Korin grows one every 30 minutes, up to five.")
            self.save_state(); self.refresh_all()
            return
        c.setdefault("inventory", {})["senzu_bean"] = int(c.get("inventory", {}).get("senzu_bean", 0)) + 1
        self.state["korin_senzu_stock"] = stock - 1
        self.state["korin_senzu_next_at"] = max(float(self.state.get("korin_senzu_next_at", 0) or 0), time.time() + 1800.0) if stock >= 5 else self.state.get("korin_senzu_next_at", time.time() + 1800.0)
        self.log(f"You claimed a Senzu Bean from Korin. {stock - 1}/5 remain in the crop.")
        self.save_state(); self.push_client_state(); self.refresh_all()

    def drop_inventory_item(self, item_key, quantity=1):
        if not self.can_act(): return
        c = self.char(); item = ITEMS_DB.get(item_key)
        if self.net_role == "client":
            self._net_send(self.net_sock, {"type":"drop_inventory_item", "item_key":str(item_key), "quantity":int(quantity)})
            return
        if not item: return
        owned = int(c.get("inventory", {}).get(item_key, 0)); quantity = max(1, min(owned, int(quantity)))
        if owned < quantity: return
        for slot, equipped_key in list(c.get("equipped", {}).items()):
            if equipped_key == item_key: c["equipped"][slot] = None
        c["inventory"][item_key] = owned - quantity
        if c["inventory"][item_key] <= 0: c["inventory"].pop(item_key, None)
        _drop = {"id":uuid.uuid4().hex,"item_key":item_key,"quantity":quantity,"planet":c["planet"],"area":c["area"],"sub_area":c.get("sub_area"),"dropped_by":c["name"]}
        if item.get("category") == "armor": _drop["durability"] = c.setdefault("armor_durability",{}).get(item_key,item.get("durability",100))
        elif item.get("category") == "underwear": _drop["durability"] = c.setdefault("underwear_durability",{}).get(item_key,100)
        self.state.setdefault("dropped_items", []).append(_drop)
        self.save_state(); self.push_client_state(); self.refresh_all()
        self.log(f"Dropped {quantity}x {item['name']} here.")

    def pickup_dropped_item(self, drop_id):
        if not self.can_act(): return
        if self.net_role == "client":
            self._net_send(self.net_sock, {"type":"pickup_ground_item", "drop_id":str(drop_id)})
            return
        c = self.char(); drops = self.state.setdefault("dropped_items", [])
        drop = next((x for x in drops if x.get("id") == drop_id), None)
        if not drop or (drop.get("planet"),drop.get("area"),drop.get("sub_area")) != (c.get("planet"),c.get("area"),c.get("sub_area")):
            self.refresh_all(); return
        key = drop.get("item_key")
        if key not in ITEMS_DB: return
        c.setdefault("inventory", {})[key] = c["inventory"].get(key, 0) + max(1,int(drop.get("quantity",1)))
        if "durability" in drop:
            if ITEMS_DB[key].get("category") == "armor": c.setdefault("armor_durability",{})[key] = int(drop["durability"])
            elif ITEMS_DB[key].get("category") == "underwear": c.setdefault("underwear_durability",{})[key] = int(drop["durability"])
        drops.remove(drop); self.save_state(); self.push_client_state(); self.refresh_all()
        self.log(f"Picked up {ITEMS_DB[key]['name']}.")

    def pickup_dropped_dragonball(self, drop_id):
        if not self.can_act():
            return
        if self.net_role == "client":
            self._net_send(self.net_sock, {"type": "pickup_ground_dragonball", "drop_id": str(drop_id)})
            return
        c = self.char()
        drops = self.state.setdefault("dropped_items", [])
        drop = next((x for x in drops if x.get("id") == drop_id), None)
        if not drop or drop.get("planet") != c.get("planet") or drop.get("area") != c.get("area") or drop.get("sub_area") != c.get("sub_area"):
            self.refresh_all()
            return
        key = drop.get("item_key")
        if key not in ITEMS_DB or ITEMS_DB[key].get("category") != "dragonball":
            return
        c.setdefault("inventory", {})[key] = c["inventory"].get(key, 0) + 1
        drops.remove(drop)
        self.save_state(); self.push_client_state(); self.refresh_all()
        self.log(f"Recovered {ITEMS_DB[key]['name']} from the ground where {drop.get('dropped_by','a fallen fighter')} fell.")

    def pickup_dragonball(self, item_key, db_set, star_str):
        if not self.can_act():
            return
        c = self.char()
        db_obj = self.state.get("dragonballs", {}).get(db_set, {})
        locs = db_obj.get("locations", {})
        if db_obj.get("pending_scatter") or time.time() < db_obj.get("inactive_until", db_obj.get("spread_until", 0)):
            return
        if locs.get(star_str) != c["area"]:
            self.refresh_all()
            return
        del locs[star_str]
        c["inventory"][item_key] = c["inventory"].get(item_key, 0) + 1
        total_have = self._count_player_db_set(c, db_set)
        self.save_state()
        self.push_client_state()
        self.refresh_all()
        self.log(f"Found {ITEMS_DB[item_key]['name']}! Placed in your inventory ({total_have}/7 {db_set.title()} Dragon Balls).")

    def scan_target(self, target_name, raw_pl, is_player=False, target_char=None):
        if not self.can_act():
            return
        c = self.char()
        sc_key = c["equipped"].get("scouter")
        if not sc_key or sc_key not in ITEMS_DB:
            messagebox.showwarning("No Scouter Equipped", "Equip a Scouter from your Inventory first to scan power levels!")
            return
        max_scan = ITEMS_DB[sc_key]["max_scan"]
        disp_pl = raw_pl
        supp_note = ""
        if is_player and target_char and target_char.get("suppressed_active"):
            disp_pl = compute_pl(target_char, ignore_suppression=False)
            supp_note = " (Suppressed reading)"
        if disp_pl > max_scan:
            c["inventory"][sc_key] = max(0, c["inventory"].get(sc_key, 0) - 1)
            c["equipped"]["scouter"] = None
            self.log(f"BEEP-BEEP-CRACK! {target_name}'s power level exceeded {max_scan:,} and shattered your {ITEMS_DB[sc_key]['name']}!")
            messagebox.showwarning("Scouter Exploded!", f"{target_name}'s power level overloaded your Scouter (max {max_scan:,})!")
        else:
            self.log(f"[Scouter Scan] {target_name} — Power Level: {disp_pl:,}{supp_note}")
        self.save_state()
        self.push_client_state()
        self.refresh_all()

    def sense_target_npc(self, npc_name):
        if not self.can_act():
            return
        c = self.char()
        nd = NPCS_DB.get(npc_name, {})
        self.advance_skill_mastery(c, "Sense", True)
        msg = self._sense_only_pl_text_for_npc(c, nd.get("pl", 100))
        self.save_state()
        self.push_client_state()
        self.log(f"[Sense] {npc_name}: {msg}")

    def sense_target_char(self, target_ch):
        if not self.can_act():
            return
        c = self.char()
        self.advance_skill_mastery(c, "Sense", True)
        msg = self._visible_pl_text_for_char(c, target_ch)
        self.save_state()
        self.push_client_state()
        self.log(f"[Sense] {target_ch['name']}: {msg}")

    def _on_racial_trait_hover(self, event):
        row_id = self.racial_traits_tree.identify_row(event.y)
        if not row_id:
            self._hide_racial_trait_hover()
            return
        trait = str(self.racial_traits_tree.item(row_id, "values")[0])
        if trait == self._racial_tip_trait:
            return
        self._hide_racial_trait_hover()
        self._racial_tip_trait = trait
        race = self.char().get("race", "Unknown") if self.has_created_char else "Unknown"
        tip = tk.Toplevel(self.root)
        tip.wm_overrideredirect(True)
        tip.configure(bg="#0f172a")
        tip.wm_geometry(f"+{event.x_root + 14}+{event.y_root + 14}")
        tk.Label(tip, text=racial_trait_tooltip(race, trait), justify=tk.LEFT, bg="#0f172a", fg="#f8fafc", relief=tk.SOLID, borderwidth=1, font=("Segoe UI", 9), padx=9, pady=6, wraplength=360).pack()
        self._racial_tip = tip

    def _hide_racial_trait_hover(self, _event=None):
        tip = getattr(self, "_racial_tip", None)
        if tip:
            try: tip.destroy()
            except Exception: pass
        self._racial_tip = None
        self._racial_tip_trait = None

    def _draw_injury_diagram(self, gender="Male"):
        canvas = self.injury_diagram
        gender_shape = "Female" if gender == "Female" else "Male"
        if self._injury_diagram_gender == gender_shape and self.injury_shape_ids:
            return
        canvas.delete("all")
        self.injury_shape_ids = {}
        # Subtle holographic hex-grid backdrop.
        for _row in range(0, 260, 18):
            for _col in range(-8, 250, 21):
                _x = _col + (10 if (_row // 18) % 2 else 0); _y = _row
                _pts = [(_x+5,_y),(_x+10,_y+3),(_x+10,_y+9),(_x+5,_y+12),(_x,_y+9),(_x,_y+3)]
                canvas.create_polygon(_pts, outline="#163b55", fill="", width=1, tags=("holo_bg",))
        outline = "#7dd3fc"
        base = "#172554"
        self.injury_shape_ids["Head"] = [canvas.create_oval(94, 12, 136, 54, outline=outline, width=3, fill=base, tags=("Head",))]
        if gender_shape == "Female":
            torso = canvas.create_polygon(88, 60, 142, 60, 153, 83, 146, 103, 137, 116, 143, 137, 87, 137, 93, 116, 84, 103, 77, 83, smooth=True, outline=outline, width=3, fill=base, tags=("Torso",))
            # Cleaner feminine athletic silhouette with subtle, non-explicit chest shaping.
            canvas.create_arc(88, 66, 116, 96, start=205, extent=145, style=tk.ARC, outline="#60a5fa", width=2, tags=("Torso",))
            canvas.create_arc(114, 66, 142, 96, start=190, extent=145, style=tk.ARC, outline="#60a5fa", width=2, tags=("Torso",))
            canvas.create_arc(94, 91, 136, 124, start=205, extent=130, style=tk.ARC, outline="#315b91", width=1, tags=("Torso",))
            left_arm = canvas.create_line(88, 67, 43, 132, fill=outline, width=12, capstyle=tk.ROUND, tags=("Left Arm",))
            right_arm = canvas.create_line(142, 67, 187, 132, fill=outline, width=12, capstyle=tk.ROUND, tags=("Right Arm",))
            left_leg = canvas.create_line(99, 135, 82, 220, fill=outline, width=14, capstyle=tk.ROUND, tags=("Left Leg",))
            right_leg = canvas.create_line(131, 135, 148, 220, fill=outline, width=14, capstyle=tk.ROUND, tags=("Right Leg",))
        else:
            torso = canvas.create_polygon(82, 61, 148, 61, 155, 88, 145, 137, 85, 137, 75, 88, smooth=True, outline=outline, width=3, fill=base, tags=("Torso",))
            left_arm = canvas.create_line(82, 69, 42, 132, fill=outline, width=13, capstyle=tk.ROUND, tags=("Left Arm",))
            right_arm = canvas.create_line(148, 69, 188, 132, fill=outline, width=13, capstyle=tk.ROUND, tags=("Right Arm",))
            left_leg = canvas.create_line(99, 137, 82, 220, fill=outline, width=15, capstyle=tk.ROUND, tags=("Left Leg",))
            right_leg = canvas.create_line(131, 137, 148, 220, fill=outline, width=15, capstyle=tk.ROUND, tags=("Right Leg",))
        self.injury_shape_ids["Torso"] = [torso]
        self.injury_shape_ids["Left Arm"] = [left_arm]
        self.injury_shape_ids["Right Arm"] = [right_arm]
        self.injury_shape_ids["Left Leg"] = [left_leg]
        self.injury_shape_ids["Right Leg"] = [right_leg]
        self.injury_shape_ids["Tail"] = [canvas.create_line(115, 137, 115, 198, fill=outline, width=5, capstyle=tk.ROUND, tags=("Tail",))]
        for part in ("Head", "Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg", "Tail"):
            canvas.tag_bind(part, "<Enter>", lambda _e, p=part: self._show_injury_hover(p))
            canvas.tag_bind(part, "<Leave>", lambda _e: self.hide_inventory_tooltip())
        self._injury_diagram_gender = gender_shape

    def _injury_tooltip_text(self, part):
        entries=(self.char().get("injury_map",{}) or {}).get(part,[]) or []
        if not entries: return f"{part}\nNo recorded injuries."
        lines=[f"{part} — {len(entries)} injury(s)"]
        for inj in entries:
            _severity = float(inj.get("severity", 0) or 0)
            _level = "Severe" if inj.get("type") in ("Broken Bone", "Severed Limb") or _severity >= 0.75 else "Injury"
            lines.append(f"• {_level}: {inj.get('type','Injury')} — {inj.get('days_remaining','?')} day(s) remaining")
        return "\n".join(lines)

    def _show_injury_hover(self, part):
        # Reuse a compact floating tooltip near the map.
        self.hide_inventory_tooltip()
        tip=tk.Toplevel(self.root); tip.wm_overrideredirect(True); tip.configure(bg="#111827")
        try:
            x=self.injury_diagram.winfo_rootx()+self.injury_diagram.winfo_width()+8
            y=self.injury_diagram.winfo_rooty()+30
            tip.wm_geometry(f"+{x}+{y}")
        except Exception: pass
        tk.Label(tip,text=self._injury_tooltip_text(part),bg="#111827",fg="#f8fafc",justify=tk.LEFT,padx=10,pady=8).pack()
        self._inventory_tip=tip

    def hide_inventory_tooltip(self, _event=None):
        tip=getattr(self,"_inventory_tip",None)
        if tip:
            try: tip.destroy()
            except Exception: pass
            self._inventory_tip=None

    def on_inventory_hover(self, event):
        if not self.has_created_char: return
        iid=self.inv_listbox.identify_row(event.y)
        if not iid: self.hide_inventory_tooltip(); return
        item=ITEMS_DB.get(iid)
        if not item: return
        self.hide_inventory_tooltip()
        tip=tk.Toplevel(self.root); tip.wm_overrideredirect(True); tip.configure(bg="#111827")
        tip.wm_geometry(f"+{event.x_root+16}+{event.y_root+12}")
        rarity=item_rarity(item); color=RARITY_COLORS[rarity]
        tk.Label(tip,text=f"{item.get('name',iid)}  ·  {rarity}",bg="#111827",fg=color,font=("Segoe UI",10,"bold"),padx=10,pady=6).pack(anchor=tk.W)
        tk.Label(tip,text=f"{item.get('desc','')}\nType: {item.get('category','item').title()}\nValue: {item.get('price',0):,} Zeni",bg="#111827",fg="#e5e7eb",justify=tk.LEFT,wraplength=300,padx=10,pady=7).pack(anchor=tk.W)
        self._inventory_tip=tip

    def on_inv_right_click(self, event):
        if not self.has_created_char or not self.inv_item_keys:
            return
        iid = self.inv_listbox.identify_row(event.y)
        if not iid:
            return
        item_key = iid
        self.inv_listbox.selection_set(iid)
        item = ITEMS_DB[item_key]
        c = self.char()

        menu = tk.Menu(self.root, tearoff=0, bg="#182033", fg="#f8fafc", activebackground="#38bdf8", activeforeground="#0f172a")
        cat = item["category"]
        if cat == "food":
            menu.add_command(label=f"Eat {item['name']}", command=lambda k=item_key: self.consume_item(k))
        elif cat == "drink":
            menu.add_command(label=f"Drink {item['name']}", command=lambda k=item_key: self.consume_item(k))
        elif cat == "consumable":
            menu.add_command(label=f"Use {item['name']}", command=lambda k=item_key: self.use_consumable(k))
        elif cat == "bath_product":
            menu.add_command(label=f"Use {item['name']} while bathing", command=lambda k=item_key: self.use_bath_product(k))
        elif cat == "key" and item_key == "dragon_radar":
            menu.add_command(label="Scan with Dragon Radar", command=self.use_dragon_radar)
        elif cat == "dragonball":
            db_set = item["db_set"]
            cnt = self._count_player_db_set(c, db_set)
            menu.add_command(label=f"Dragon Ball Set Progress: {cnt}/7", state=tk.DISABLED)
            if cnt == 7:
                menu.add_command(label="Summon the Dragon!", command=self.summon_dragon_dialog)
        elif cat == "armor":
            slot = f"armor_{item.get('armor_slot', 'torso')}"
            is_eq = c["equipped"].get(slot) == item_key
            lbl = f"Unequip {item['name']}" if is_eq else f"Equip {item['name']}"
            menu.add_command(label=lbl, command=lambda sl=slot, k=item_key: self.toggle_equip(sl, k))
        elif cat == "underwear":
            slot = item.get("equipment_slot", "underwear")
            is_eq = c["equipped"].get(slot) == item_key
            lbl = f"Unequip {item['name']}" if is_eq else f"Equip {item['name']}"
            menu.add_command(label=lbl, command=lambda sl=slot, k=item_key: self.toggle_equip(sl, k))
        elif cat in ("scouter", "weights", "mount", "fusion"):
            slot = "fusion_item" if cat == "fusion" else cat
            is_eq = c["equipped"].get(slot) == item_key
            lbl = f"Unequip {item['name']}" if is_eq else f"Equip {item['name']}"
            menu.add_command(label=lbl, command=lambda s=slot, k=item_key: self.toggle_equip(s, k))
        elif cat == "furniture":
            menu.add_command(label=f"Place {item['name']} in Current Home", command=lambda k=item_key: self.place_furniture(k))
        elif cat == "gravitron":
            menu.add_command(label=f"Install {item['name']} in Current Home", command=lambda k=item_key: self.install_gravitron_from_inv(k, "home"))
            menu.add_command(label=f"Install {item['name']} on Spaceship", command=lambda k=item_key: self.install_gravitron_from_inv(k, "ship"))
        if int(c.get("inventory", {}).get(item_key, 0)) > 0:
            menu.add_separator()
            menu.add_command(label=f"Drop 1x {item['name']}", command=lambda k=item_key: self.drop_inventory_item(k, 1))
            if int(c["inventory"].get(item_key, 0)) > 1:
                menu.add_command(label=f"Drop All ({c['inventory'][item_key]})", command=lambda k=item_key: self.drop_inventory_item(k, c["inventory"].get(k,0)))
        menu.tk_popup(event.x_root, event.y_root)

    def use_bath_product(self, item_key):
        c = self.char(); item = ITEMS_DB.get(item_key, {})
        if not c.get("bathing_until") or time.time() >= c.get("bathing_until",0) or (c.get("planet"),c.get("area")) != (c.get("bath_house_planet"),c.get("bath_house_area")):
            messagebox.showinfo("Bath Product", "You must be actively bathing at a bath house or installed tub to use soap or shampoo."); return
        if c.get("inventory",{}).get(item_key,0) <= 0: return
        c["inventory"][item_key] -= 1
        if c["inventory"][item_key] <= 0: c["inventory"].pop(item_key,None)
        c["hygiene"] = min(100, float(c.get("hygiene",0)) + item.get("hygiene_restore",20))
        c["bath_scent"] = item.get("scent", "fresh soap")
        c["bath_scent_until"] = time.time() + 3600
        c["bathing_until"] = max(c.get("bathing_until",0), time.time()+60)
        self.log(f"Used {item['name']}; Hygiene improved and a {c['bath_scent']} fragrance now lingers for an hour.")
        self.save_state(); self.push_client_state(); self.refresh_all()

    def consume_item(self, item_key):
        if not self.can_act():
            return
        c = self.char()
        if not c.get("alive", True):
            messagebox.showinfo("Deceased", "Deceased spirits do not need food or drink.")
            return
        if c["inventory"].get(item_key, 0) <= 0:
            return
        item = ITEMS_DB[item_key]
        c["inventory"][item_key] -= 1
        if item.get("hunger"):
            c["hunger"] = min(100, c["hunger"] + item["hunger"])
        if item.get("thirst"):
            c["thirst"] = min(100, c["thirst"] + item["thirst"])
        st, amt = item["stat_buff"]
        c["stats"][st] += amt
        self.save_state()
        self.push_client_state()
        self.refresh_all()
        self.log(f"Consumed {item['name']} (+{amt} {st.upper()}, XP Rate {get_xp_bonus(c):.2f}x).")

    def use_consumable(self, item_key):
        if not self.can_act():
            return
        c = self.char()
        if c["inventory"].get(item_key, 0) <= 0:
            return
        if item_key == "senzu_bean":
            c["inventory"][item_key] -= 1
            c["hunger"] = 100
            c["thirst"] = 100
            c["sleep"] = 100
            c["hp"] = get_max_hp(c)
            c["ki_pool"] = get_max_ki(c)
            c["stamina_pool"] = get_max_stamina(c)
            c["injuries"] = []
            c["injury_map"] = {part: [] for part in ("Head", "Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg", "Tail")}
            self.save_state()
            self.push_client_state()
            self.refresh_all()
            self.log("Ate a Senzu Bean! HP, Ki, Stamina, Hunger, Thirst, Fatigue & all injuries fully restored!")
        elif item_key == "saibaman_seed":
            c["inventory"][item_key] -= 1
            self.save_state()
            self.push_client_state()
            self.refresh_all()
            self.log("Planted a Saibaman Seed! A Saibaman (PL 1,200) leaps out of the ground!")
            self.start_combat([{"name": "Planted Saibaman", "pl": 1200, "is_npc": True, "is_monster": True}])

    def use_dragon_radar(self):
        if not self.can_act():
            return
        c = self.char()
        p_name = c["planet"]
        db_set = PLANETS[p_name].get("has_dragonballs")
        if not db_set:
            messagebox.showinfo("Dragon Radar", f"No Dragon Balls exist on Planet {p_name}. Travel to Earth or Namek!")
            return
        self._ensure_dragonballs_scattered()
        db_obj = self.state["dragonballs"][db_set]
        now = time.time()
        inactive_until = db_obj.get("inactive_until", db_obj.get("spread_until", 0))
        if db_obj.get("pending_scatter") or now < inactive_until:
            rem = self.format_duration(max(0, inactive_until - now))
            messagebox.showinfo("Dragon Radar", f"The {db_set.title()} Dragon Balls are dormant after the wish. They will scatter and become detectable again in {rem}.")
            return
        locs = db_obj.get("locations", {})
        collected_count = self._count_player_db_set(c, db_set)
        lines = [f"=== {db_set.title()} Dragon Radar Scan ({collected_count}/7 in your bag) ==="]
        for star in range(1, 8):
            s_key = str(star)
            if c["inventory"].get(f"{db_set}_db_{star}", 0) > 0:
                lines.append(f"  {star}-Star Ball: [IN YOUR INVENTORY]")
            elif s_key in locs:
                here_mark = " <-- RIGHT HERE!" if locs[s_key] == c["area"] else ""
                lines.append(f"  {star}-Star Ball: Detected at {locs[s_key]}{here_mark}")
            else:
                lines.append(f"  {star}-Star Ball: Held by another fighter")
        lines.append("\nTravel to the detected area and check 'Area Entities' to pick up the Dragon Ball!")
        messagebox.showinfo("Capsule Dragon Radar", "\n".join(lines))

    def toggle_equip(self, slot, item_key):
        if not self.can_act():
            return
        c = self.char()
        item_info = ITEMS_DB.get(item_key, {})
        allowed_genders = item_info.get("allowed_genders")
        if allowed_genders and c.get("gender") not in allowed_genders:
            messagebox.showwarning("Not Designed for This Character", "This undergarment is not available for the selected character's sex.")
            return
        if c["equipped"].get(slot) == item_key:
            c["equipped"][slot] = None
            self.log(f"Unequipped {ITEMS_DB[item_key]['name']}.")
        else:
            c["equipped"][slot] = item_key
            if ITEMS_DB.get(item_key, {}).get("category") == "armor":
                current_durability = c.setdefault("armor_durability", {}).get(item_key, 0)
                if current_durability <= 0:
                    c["armor_durability"][item_key] = ITEMS_DB[item_key].get("durability", 100)
            self.log(f"Equipped {ITEMS_DB[item_key]['name']}.")
        self.save_state()
        self.push_client_state()
        self.refresh_all()

    def place_furniture(self, item_key):
        if not self.can_act():
            return
        c = self.char()
        prop = self._get_owned_home_in_area(c, c["planet"], c["area"])
        if not prop:
            messagebox.showwarning("No Home Here", "You do not own an Apartment, House, or Mansion in this area!")
            return
        max_f = HOUSING_LIMITS[prop["tier"]]["max_furniture"]
        if len(prop.get("furniture", [])) >= max_f:
            messagebox.showwarning("Furniture Cap", f"Your {HOUSING_LIMITS[prop['tier']]['name']} holds max {max_f} furniture items.")
            return
        c["inventory"][item_key] -= 1
        prop.setdefault("furniture", []).append(ITEMS_DB[item_key]["name"])
        if prop.get("id") == f"{c.get('home_planet')}:{c.get('home_area')}:{c.get('home_unit')}":
            c["furniture"] = list(prop["furniture"])
        self.save_state()
        self.push_client_state()
        self.refresh_all()
        self.log(f"Placed {ITEMS_DB[item_key]['name']} in your {HOUSING_LIMITS[prop['tier']]['name']} ({prop['unit']})!")

    def remove_placed_furniture(self):
        if not self.can_act():
            return
        c = self.char()
        prop = self._get_owned_home_in_area(c, c["planet"], c["area"])
        if not prop:
            messagebox.showwarning("No Home Here", "Travel to the area where your home is located to remove furniture.")
            return
        sel = self.home_furniture_lb.curselection()
        if not sel:
            messagebox.showinfo("Select Furniture", "Select a placed furniture item in the Housing tab list first.")
            return
        fname = self.home_furniture_lb.get(sel[0])
        if fname not in prop.get("furniture", []):
            return
        prop["furniture"].remove(fname)
        if prop.get("id") == f"{c.get('home_planet')}:{c.get('home_area')}:{c.get('home_unit')}":
            c["furniture"] = list(prop["furniture"])
        item_k = next((k for k, v in ITEMS_DB.items() if v.get("name") == fname), None)
        if item_k:
            c["inventory"][item_k] = c["inventory"].get(item_k, 0) + 1
        self.save_state()
        self.push_client_state()
        self.refresh_all()
        self.log(f"Removed {fname} from {prop['unit']} and returned it to your inventory.")

    def set_home_gravity(self):
        if not self.can_act(): return
        c=self.char(); prop=self._is_inside_owned_home(c)
        if not prop or not prop.get("gravitron"):
            messagebox.showinfo("Set Gravity","Install a Gravitron and enter your home first."); return
        maximum=int(prop.get("gravitron",100))
        value=simpledialog.askinteger("Set Gravity",f"Choose gravity from 2xG to {maximum}xG:",minvalue=2,maxvalue=maximum,parent=self.root)
        if value is None: return
        pl=compute_pl(c,ignore_suppression=True)
        required=max(100,int(value*value*100))
        if value>max(2,int(math.sqrt(max(1,pl)/100))):
            if not messagebox.askyesno("Lethal Gravity Warning",f"Your PL {pl:,} is below the estimated safe requirement ({required:,}). This setting may kill you. Continue?"): return
        prop["gravity_setting"]=int(value); prop["gravity_enabled"]=True
        self.log(f"Gravitron set to {value}xG. Your body strains against the increased gravity.")
        if value>max(2,int(math.sqrt(max(1,pl)/100))):
            self.log(f"Warning: {value}xG exceeds your estimated tolerance. Continued exposure will cause escalating injuries and may be fatal.")
        self.save_state(); self.push_client_state(); self.refresh_all()

    def toggle_home_gravity(self):
        if not self.can_act(): return
        c=self.char(); prop=self._is_inside_owned_home(c)
        if not prop or not prop.get("gravitron"):
            messagebox.showinfo("Gravitron","No installed home Gravitron is accessible here."); return
        prop["gravity_enabled"]=not prop.get("gravity_enabled",False)
        self.log(f"Home Gravitron {'activated' if prop['gravity_enabled'] else 'deactivated'} at {prop.get('gravity_setting',prop.get('gravitron'))}xG.")
        self.save_state(); self.push_client_state(); self.refresh_all()

    def open_home_storage(self):
        if not self.can_act(): return
        c=self.char(); prop=self._is_inside_owned_home(c)
        if not prop:
            messagebox.showinfo("Storage","Storage is only accessible inside your owned home."); return
        placed=[x for x in prop.get("furniture",[]) if "Storage Box" in str(x)]
        capacities=[]
        for label in placed:
            key=next((k for k,v in ITEMS_DB.items() if v.get("name")==label),None)
            if key: capacities.append(int(ITEMS_DB[key].get("storage_capacity",0)))
        capacity=sum(capacities)
        if capacity<=0:
            messagebox.showinfo("Storage","Place a Storage Box furniture item in your home first."); return
        storage=c.setdefault("home_storage",{})
        win=tk.Toplevel(self.root); win.title("Home Storage"); win.geometry("640x480"); win.configure(bg="#0c101a")
        ttk.Label(win,text=f"HOME STORAGE · {sum(storage.values())}/{capacity} stacks",font=("Segoe UI",13,"bold"),foreground="#fbbf24",padding=10).pack(anchor=tk.W)
        tree=ttk.Treeview(win,columns=("qty",),show="tree headings"); tree.heading("#0",text="Stored Item"); tree.heading("qty",text="Quantity"); tree.pack(fill=tk.BOTH,expand=True,padx=10,pady=8)
        def redraw():
            tree.delete(*tree.get_children())
            for k,q in storage.items():
                if q>0 and k in ITEMS_DB: tree.insert("",tk.END,iid=k,text=ITEMS_DB[k]["name"],values=(q,))
        def deposit():
            sel=self.inv_listbox.selection()
            if not sel: messagebox.showinfo("Storage","Select an item in Inventory first.",parent=win); return
            key=sel[0]
            if key not in c.get("inventory",{}) or c["inventory"].get(key,0)<=0: return
            if key not in storage and len([x for x in storage.values() if x>0])>=capacity: messagebox.showwarning("Storage Full","No free stack slots remain.",parent=win); return
            c["inventory"][key]-=1; storage[key]=storage.get(key,0)+1; redraw(); self.refresh_all()
        def withdraw():
            sel=tree.selection()
            if not sel:return
            key=sel[0]; storage[key]-=1; c.setdefault("inventory",{})[key]=c["inventory"].get(key,0)+1
            if storage[key]<=0: storage.pop(key,None)
            redraw(); self.refresh_all()
        bar=ttk.Frame(win); bar.pack(fill=tk.X,padx=10,pady=8)
        ttk.Button(bar,text="Store Selected Inventory Item",command=deposit).pack(side=tk.LEFT,padx=4)
        ttk.Button(bar,text="Withdraw Selected",command=withdraw).pack(side=tk.LEFT,padx=4)
        redraw()

    def install_gravitron_from_inv(self, item_key, target):
        if not self.can_act():
            return
        c = self.char()
        max_g = ITEMS_DB[item_key]["max_g"]
        if target == "home":
            prop = self._get_owned_home_in_area(c, c["planet"], c["area"])
            if not prop:
                messagebox.showwarning("No Home Here", "Travel to the city/area where you own an Apartment, House, or Mansion first!")
                return
            c["inventory"][item_key] -= 1
            prop["gravitron"] = max_g
            prop["gravity_setting"] = 2
            prop["gravity_enabled"] = False
            c["home_gravitron"] = max_g
            self.log(f"Installed {ITEMS_DB[item_key]['name']} in your {HOUSING_LIMITS[prop['tier']]['name']} ({prop['unit']})!")
        else:
            if not c.get("ship"):
                messagebox.showwarning("No Ship", "You do not own a spaceship yet!")
                return
            c["inventory"][item_key] -= 1
            c["ship_gravitron"] = max_g
            c["ship_gravity_setting"] = 2
            c["ship_gravity_enabled"] = False
            self.log(f"Installed {ITEMS_DB[item_key]['name']} onto your {SHIPS[c['ship']]['name']}!")
        self.save_state()
        self.push_client_state()
        self.refresh_all()

    def set_ship_gravity(self):
        if not self.can_act(): return
        c=self.char(); maximum=int(c.get("ship_gravitron") or 0)
        if not c.get("ship") or maximum<2:
            messagebox.showinfo("Ship Gravitron","Install a Gravitron on your spaceship first."); return
        value=simpledialog.askinteger("Set Ship Gravity",f"Choose gravity from 2xG to {maximum}xG:",minvalue=2,maxvalue=maximum,parent=self.root)
        if value is None:return
        safe=max(2,int(math.sqrt(max(1,compute_pl(c,ignore_suppression=True))/100)))
        if value>safe and not messagebox.askyesno("Lethal Gravity Warning",f"Your estimated safe limit is {safe}xG. This setting may kill you. Continue?"):return
        c["ship_gravity_setting"]=value; c["ship_gravity_enabled"]=True
        self.log(f"Spaceship Gravitron set to {value}xG.")
        if value>safe:
            self.log(f"Warning: {value}xG exceeds your estimated tolerance. Continued exposure aboard ship may be fatal.")
        self.save_state();self.push_client_state();self.refresh_all()

    def toggle_ship_gravity(self):
        if not self.can_act():return
        c=self.char()
        if not c.get("ship_gravitron"):
            messagebox.showinfo("Ship Gravitron","Install a Gravitron on your ship first.");return
        c["ship_gravity_enabled"]=not c.get("ship_gravity_enabled",False)
        self.log(f"Ship Gravitron {'activated' if c['ship_gravity_enabled'] else 'deactivated'}.")
        self.save_state();self.push_client_state();self.refresh_all()

    def upgrade_ship_grav(self):
        if not self.can_act():
            return
        c = self.char()
        for k in sorted((k for k,v in ITEMS_DB.items() if v.get("category")=="gravitron"),key=lambda k: ITEMS_DB[k].get("max_g",0),reverse=True):
            if c["inventory"].get(k, 0) > 0:
                self.install_gravitron_from_inv(k, "ship")
                return
        messagebox.showinfo("No Gravitron in Bag", "Buy a Gravitron (Tier 1–3) from Bulma at Capsule Corp HQ first!")

    def upgrade_home_grav(self):
        if not self.can_act():
            return
        c = self.char()
        for k in sorted((k for k,v in ITEMS_DB.items() if v.get("category")=="gravitron"),key=lambda k: ITEMS_DB[k].get("max_g",0),reverse=True):
            if c["inventory"].get(k, 0) > 0:
                self.install_gravitron_from_inv(k, "home")
                return
        messagebox.showinfo("No Gravitron in Bag", "Buy a Gravitron (Tier 1–3) from Bulma at Capsule Corp HQ first!")

    def open_apartment_dialog(self):
        if not self.can_act():
            return
        c = self.char()
        comp_key = f"{c['planet']}:{c['area']}"
        owned_map = self.state.setdefault("apartments_owned", {}).setdefault(comp_key, {})

        win = tk.Toplevel(self.root)
        win.title(f"Apartment Complex (20 Units) — {c['area']}")
        win.geometry("500x430")
        win.configure(bg="#141b2b")

        lb = tk.Listbox(win, height=15, bg="#101726", fg="#f8fafc", font=("Consolas", 9))
        lb.pack(fill=tk.BOTH, expand=True, padx=10, pady=8)
        for u in range(1, 21):
            u_str = f"Unit {u}"
            owner = owned_map.get(u_str)
            status = f"Owned by {owner}" if owner else "Vacant (8,000 Zeni)"
            lb.insert(tk.END, f"{u_str:8s} | {status}")

        def rent_unit():
            sel = lb.curselection()
            if not sel:
                return
            u_num = sel[0] + 1
            u_str = f"Unit {u_num}"
            if owned_map.get(u_str):
                messagebox.showinfo("Occupied", f"{u_str} is already owned by {owned_map[u_str]}.")
                return
            if c["zeni"] < 8000:
                messagebox.showwarning("Not Enough Zeni", "Need 8,000 Zeni to buy this apartment unit.")
                return
            c["zeni"] -= 8000
            owned_map[u_str] = c["name"]
            c["home_tier"] = "apartment"
            c["home_planet"] = c["planet"]
            c["home_area"] = c["area"]
            c["home_unit"] = u_str
            c.setdefault("owned_properties", []).append({
                "id": f"{c['planet']}:{c['area']}:{u_str}",
                "tier": "apartment",
                "planet": c["planet"],
                "area": c["area"],
                "unit": u_str,
                "furniture": [],
                "gravitron": None,
            })
            self.save_state()
            self.push_client_state()
            self.refresh_all()
            self.log(f"Purchased Apartment {u_str} in {c['area']}! Enter it anytime via Sub-Area -> 'My Apartment ({u_str})'.")
            win.destroy()

        ttk.Button(win, text="Buy Selected Unit (8,000 Zeni)", style="Accent.TButton", command=rent_unit).pack(pady=6)

    def open_neighborhood_dialog(self):
        if not self.can_act():
            return
        c = self.char()
        win = tk.Toplevel(self.root)
        win.title(f"Real Estate Broker — {c['area']}")
        win.configure(bg="#141b2b")

        ttk.Label(win, text="Purchase a Neighborhood Residence (creates your own private area):", padding=10).pack()

        def buy_prop(tier, cost):
            if c["zeni"] < cost:
                messagebox.showwarning("Not Enough Zeni", f"Need {cost:,} Zeni.")
                return
            c["zeni"] -= cost
            label = f"{HOUSING_LIMITS[tier]['name']} #{len(c.get('owned_properties', [])) + 1}"
            c["home_tier"] = tier
            c["home_planet"] = c["planet"]
            c["home_area"] = c["area"]
            c["home_unit"] = label
            c.setdefault("owned_properties", []).append({
                "id": f"{c['planet']}:{c['area']}:{label}",
                "tier": tier,
                "planet": c["planet"],
                "area": c["area"],
                "unit": label,
                "furniture": [],
                "gravitron": None,
            })
            self.save_state()
            self.push_client_state()
            self.refresh_all()
            self.log(f"Bought {label} in {c['area']}! Enter it via Sub-Area -> 'My {HOUSING_LIMITS[tier]['name']} ({label})'.")
            win.destroy()

        ttk.Button(win, text="Buy Neighborhood House (30,000 Zeni — 12 Furniture + Gravitron)", command=lambda: buy_prop("house", 30000)).pack(fill=tk.X, padx=14, pady=4)
        ttk.Button(win, text="Buy Neighborhood Mansion (120,000 Zeni — 35 Furniture + Gravitron)", style="Accent.TButton", command=lambda: buy_prop("mansion", 120000)).pack(fill=tk.X, padx=14, pady=6)

    def manage_units_dialog(self):
        if not self.can_act():
            return
        c = self.char()
        comp_key = f"{c['planet']}:{c['area']}"
        owned_map = self.state.get("apartments_owned", {}).get(comp_key, {})
        locked_map = self.state.setdefault("apartments_locked", {}).setdefault(comp_key, {})
        my_units = [u for u, o in owned_map.items() if o == c["name"]]
        if not my_units:
            messagebox.showinfo("No Units Here", "You don't own any units in this Apartment Complex.")
            return
        u = my_units[0]
        locked_map[u] = not locked_map.get(u, False)
        self.save_state()
        self.push_client_state()
        self.refresh_all()
        self.log(f"Toggled door lock for {u}: {'LOCKED' if locked_map[u] else 'UNLOCKED'}.")

    def take_bath(self):
        if not self.can_act(): return
        if self.active_battle:
            messagebox.showinfo("Bath Unavailable", "You cannot bathe while engaged in combat."); return
        c = self.char()
        if c.get("bathing_until", 0) > time.time():
            c["bathing_until"] = 0.0
            c["bath_house_sub_area"] = None
            self.log(f"{c['name']} stopped bathing.")
            self.save_state(); self.push_client_state(); self.refresh_all(); return
        bath_npcs = [n for n in self.get_area_npcs(c["planet"],c["area"],c.get("sub_area")) if NPCS_DB.get(n,{}).get("role")=="bathhouse"]
        prop = self._is_inside_owned_home(c)
        has_tub = bool(prop and any(("Soaking Tub" in str(x) or "Bath Tub" in str(x)) for x in prop.get("furniture",[])))
        if bath_npcs and not (c.get("sub_area") and ("Bath House" in str(c.get("sub_area")) or "Bathhouse" in str(c.get("sub_area")))):
            messagebox.showinfo("Bath House", "Enter the bath-house interior first, then choose Take A Bath."); return
        if not has_tub and not bath_npcs:
            messagebox.showinfo("No Bath Nearby", "There is no bath house or installed soaking tub in this area."); return
        if any(c.get("equipped",{}).get(slot) for slot in c.get("equipped",{})):
            messagebox.showwarning("Prepare to Bathe", "Unequip all armor, clothing, accessories, and equipment before bathing."); return
        c["bathing_until"] = time.time()+120
        c["bath_house_planet"] = c["planet"]; c["bath_house_area"] = c["area"]
        c["bath_house_sub_area"] = c.get("sub_area")
        c["bath_section"] = None
        self.is_training=False; self.is_resting=False
        self.log(f"{c['name']} settled into the deep soaking tub. Hygiene will recover gradually over two minutes; soap and shampoo work faster.")
        self.save_state(); self.push_client_state(); self.refresh_all()

    def open_barber_dialog(self,npc_name):
        if not self.can_act(): return
        c=self.char(); race=c.get("race"); gender=c.get("gender")
        if race in ("Namekian","Majin","Bio-Android","Frieza's Race"):
            messagebox.showinfo("Barber", "This race does not grow conventional hair. The barber can still offer grooming, but no hairstyle service is available."); return
        win=tk.Toplevel(self.root);win.title(f"{npc_name} — Barber Studio");win.geometry("480x390");win.configure(bg="#141b2b")
        ttk.Label(win,text="BARBER STUDIO",font=("Segoe UI",16,"bold"),foreground="#fbbf24",padding=12).pack(anchor=tk.W)
        ttk.Label(win,text=f"Hair growth: {float(c.get('hair_growth',0)):.1f}%",padding=8).pack(anchor=tk.W)
        hair_styles=["Short, natural","Spiky","Long, flowing","Shoulder-length","Ponytail","Braided","Bald"]
        if race in ("Saiyan","Half-Saiyan"): hair_styles=["Spiky","Short, natural","Long, flowing","Shoulder-length","Ponytail","Bald"]
        hair_var=tk.StringVar(value=c.get("appearance",{}).get("hair_style","Short, natural"))
        ttk.Label(win,text="Hairstyle").pack(anchor=tk.W,padx=12)
        ttk.Combobox(win,textvariable=hair_var,values=hair_styles,state="readonly").pack(fill=tk.X,padx=12,pady=4)
        facial_var=tk.StringVar(value=c.get("facial_hair","Clean-shaven"))
        if gender=="Male":
            ttk.Label(win,text="Facial Hair").pack(anchor=tk.W,padx=12)
            ttk.Combobox(win,textvariable=facial_var,values=["Clean-shaven","Stubble","Short beard","Full beard","Goatee","Mustache","Mutton chops"],state="readonly").pack(fill=tk.X,padx=12,pady=4)
        ttk.Label(win,text="Service fee: 150 Zeni",foreground="#94a3b8").pack(anchor=tk.W,padx=12,pady=8)
        def apply_style():
            if c.get("zeni",0)<150: messagebox.showwarning("Barber", "You need 150 Zeni for the service.",parent=win);return
            c["zeni"]-=150;c.setdefault("appearance",{})["hair_style"]=hair_var.get();c["facial_hair"]=facial_var.get();c["hair_growth"]=0.0
            self.save_state();self.push_client_state();self.refresh_all();self.log(f"{c['name']} visits {npc_name} for a fresh style.");win.destroy()
        ttk.Button(win,text="Get Haircut / Style",command=apply_style).pack(pady=12)

    def enter_bath_house(self, npc_name):
        if not self.can_act(): return
        if self.active_battle:
            messagebox.showinfo("Bath Unavailable", "You cannot enter the baths while engaged in combat."); return
        c = self.char()
        if any(c.get("equipped", {}).get(slot) for slot in c.get("equipped", {})):
            messagebox.showwarning("Prepare to Bathe", "You must unequip all armor, clothing, accessories, and equipment before entering the baths.")
            return
        fee = 250
        if c.get("zeni",0) < fee:
            messagebox.showwarning("Insufficient Zeni", f"Entry costs {fee:,} Zeni."); return
        bath_sub = NPCS_DB.get(npc_name, {}).get("bath_sub_area") or f"{c['area']} Public Bath House"
        if bath_sub not in self._get_dynamic_sub_areas(c, c["planet"], c["area"]):
            messagebox.showwarning("Bath House Unavailable", "This settlement has no accessible bath-house interior."); return
        c["zeni"] -= fee
        c["sub_area"] = bath_sub
        c["bathing_until"] = 0.0
        c["bath_house_planet"] = c["planet"]; c["bath_house_area"] = c["area"]
        c["bath_house_sub_area"] = bath_sub
        c["bath_section"] = None
        self.is_training = False; self.is_resting = False
        self.log(f"{c['name']} paid {fee:,} Zeni and entered {bath_sub}. Use Take A Bath when ready.")
        self.save_state(); self.push_client_state(); self.refresh_all()

    def open_vendor_shop(self, npc_name):
        if not self.can_act(): return
        c = self.char(); nd = NPCS_DB[npc_name]
        win = tk.Toplevel(self.root); win.title(f"Marketplace — {npc_name}"); win.geometry("1296x700"); win.minsize(1189, 620); win.configure(bg="#0c101a")
        ttk.Label(win, text=f"{npc_name.upper()} · MARKETPLACE", font=("Segoe UI", 16, "bold"), foreground="#fbbf24", padding=12).pack(anchor=tk.W)
        header = ttk.Frame(win, padding=(12, 0, 12, 8)); header.pack(fill=tk.X)
        ttk.Label(header, text=nd.get("greeting", "Browse the available goods."), wraplength=540, foreground="#94a3b8").pack(side=tk.LEFT)
        zeni_lbl = ttk.Label(header, text=f"ZENI  {c['zeni']:,}", font=("Consolas", 11, "bold"), foreground="#fbbf24"); zeni_lbl.pack(side=tk.RIGHT)
        pane=ttk.PanedWindow(win,orient=tk.HORIZONTAL); pane.pack(fill=tk.BOTH,expand=True,padx=12,pady=8)
        left=ttk.Frame(pane); right=ttk.LabelFrame(pane,text="Item Details",padding=12); pane.add(left,weight=3); pane.add(right,weight=2)
        stock_keys=set(k for k in nd.get("items",[]) if k in ITEMS_DB)
        _vendor_name=npc_name.lower()
        _allowed=None
        if "furniture" in _vendor_name: _allowed={"furniture"}
        elif "clothing" in _vendor_name or "armor" in _vendor_name or "tailor" in _vendor_name: _allowed={"armor","underwear"}
        elif "food" in _vendor_name or "diner" in _vendor_name or "chef" in _vendor_name: _allowed={"food","drink"}
        elif "weapon" in _vendor_name: _allowed={"weights","scouter"}
        if _allowed is not None:
            stock_keys={k for k in stock_keys if ITEMS_DB[k].get("category") in _allowed}
        keys=sorted(stock_keys | {k for k,q in c.get("inventory",{}).items() if q>0 and k in ITEMS_DB and ITEMS_DB[k].get("category") != "dragonball"})
        tree=ttk.Treeview(left,columns=("price","owned"),show="tree headings",height=16,style="Entity.Treeview")
        tree.heading("#0",text="Goods"); tree.heading("price",text="Price"); tree.heading("owned",text="Owned")
        tree.column("#0",width=396,minwidth=274); tree.column("price",width=115,minwidth=98,anchor=tk.E); tree.column("owned",width=80,minwidth=63,anchor=tk.CENTER)
        tree_ybar=ttk.Scrollbar(left,orient=tk.VERTICAL,command=tree.yview)
        tree_xbar=ttk.Scrollbar(left,orient=tk.HORIZONTAL,command=tree.xview)
        tree.configure(yscrollcommand=tree_ybar.set,xscrollcommand=tree_xbar.set)
        tree.pack(side=tk.TOP,fill=tk.BOTH,expand=True)
        tree_ybar.pack(side=tk.RIGHT,fill=tk.Y)
        tree_xbar.pack(side=tk.BOTTOM,fill=tk.X)
        details=tk.Text(right,height=14,wrap=tk.WORD,bg="#101726",fg="#f8fafc",insertbackground="#f8fafc",relief="flat",font=("Segoe UI",10),padx=10,pady=10); details.pack(fill=tk.BOTH,expand=True)
        for k in keys:
            it=ITEMS_DB[k]; tree.insert("",tk.END,iid=k,text=it["name"],values=(f"{it['price']:,} Z",c["inventory"].get(k,0)))
        def show_item(_event=None):
            sel=tree.selection()
            if not sel:return
            it=ITEMS_DB[sel[0]]; details.configure(state=tk.NORMAL);details.delete("1.0",tk.END)
            details.insert(tk.END,f"{it['name']}\n\n{it.get('desc','')}\n\nCATEGORY: {it.get('category','item').title()}\nPRICE: {it['price']:,} Zeni\nOWNED: {c['inventory'].get(sel[0],0)}")
            details.configure(state=tk.DISABLED)
        tree.bind("<<TreeviewSelect>>",show_item)
        def buy_sel():
            sel=tree.selection()
            if not sel:return
            k=sel[0];it=ITEMS_DB[k]
            if k not in stock_keys:
                messagebox.showinfo("Not Stocked", "This vendor will purchase this item but does not sell it.", parent=win); return
            if c["zeni"]<it["price"]: messagebox.showwarning("Not Enough Zeni",f"Need {it['price']:,} Zeni.",parent=win);return
            c["zeni"]-=it["price"];c["inventory"][k]=c["inventory"].get(k,0)+1
            tree.set(k,"owned",c["inventory"][k]);zeni_lbl.config(text=f"ZENI  {c['zeni']:,}")
            self.save_state();self.push_client_state();self.refresh_all();self.log(f"Bought {it['name']} from {npc_name} for {it['price']:,} Zeni.")
            show_item()
        def sell_sel():
            sel=tree.selection()
            if not sel:return
            k=sel[0]; it=ITEMS_DB[k]
            if it.get("category") == "dragonball":
                messagebox.showinfo("Cannot Sell", "Dragon Balls cannot be sold.", parent=win); return
            owned=int(c.get("inventory",{}).get(k,0))
            if owned<=0: return
            qty = simpledialog.askinteger("Sell Items", f"How many {it['name']} would you like to sell? (1–{owned})", parent=win, minvalue=1, maxvalue=owned)
            if qty is None: return
            unit=max(1,int(it.get("price",0)*0.35)); earn=qty*unit
            for _slot, _equipped_key in list(c.get("equipped",{}).items()):
                if _equipped_key == k: c["equipped"][_slot] = None
            c.setdefault("armor_durability",{}).pop(k,None)
            c.setdefault("underwear_durability",{}).pop(k,None)
            remaining = owned - qty
            if remaining > 0: c["inventory"][k] = remaining
            else: c["inventory"].pop(k,None)
            c["zeni"]+=earn
            tree.set(k,"owned",remaining); zeni_lbl.config(text=f"ZENI  {c['zeni']:,}")
            self.save_state();self.push_client_state();self.refresh_all();self.log(f"Sold {qty}x {it['name']} for {earn:,} Zeni.");show_item()
        buttons=ttk.Frame(win,padding=12);buttons.pack(fill=tk.X)
        ttk.Button(buttons,text="Purchase Selected",style="Accent.TButton",command=buy_sel).pack(side=tk.LEFT,padx=4)
        ttk.Button(buttons,text="Sell Selected · 35% Value",command=sell_sel).pack(side=tk.LEFT,padx=4)
        # Armor-selling NPCs can restore every currently equipped armor piece.
        sells_armor = any(ITEMS_DB.get(k, {}).get("category") == "armor" for k in stock_keys)
        if sells_armor:
            def repair_equipped_armor():
                equipped = c.setdefault("equipped", {})
                durability = c.setdefault("armor_durability", {})
                repairs = []
                total_fee = 0
                for slot in ARMOR_SLOTS:
                    key = equipped.get("armor_" + slot)
                    item = ITEMS_DB.get(key, {}) if key else {}
                    if item.get("category") != "armor":
                        continue
                    maximum = max(1, int(item.get("durability", 100)))
                    current = max(0, min(maximum, int(durability.setdefault(key, maximum))))
                    missing = maximum - current
                    if missing <= 0:
                        continue
                    # Full repair costs 20% of the item's listed purchase value.
                    fee = max(1, int(math.ceil(item.get("price", 0) * 0.20 * missing / maximum)))
                    total_fee += fee
                    repairs.append((key, item, maximum, fee))
                if not repairs:
                    messagebox.showinfo("Armor Repair", "All equipped armor is already fully repaired.", parent=win)
                    return
                if c.get("zeni", 0) < total_fee:
                    messagebox.showwarning("Insufficient Zeni", f"Repairing all equipped armor costs {total_fee:,} Zeni. You have {c.get('zeni', 0):,}.", parent=win)
                    return
                c["zeni"] -= total_fee
                for key, item, maximum, _fee in repairs:
                    durability[key] = maximum
                zeni_lbl.config(text=f"ZENI  {c['zeni']:,}")
                repaired_names = ", ".join(item.get("name", key) for key, item, _maximum, _fee in repairs)
                self.log(f"{npc_name} repaired all equipped armor ({repaired_names}) for {total_fee:,} Zeni.")
                self.save_state(); self.push_client_state(); self.refresh_all()
                messagebox.showinfo("Armor Repaired", f"All equipped armor has been fully repaired for {total_fee:,} Zeni.", parent=win)
            def current_repair_fee():
                total = 0
                for slot in ARMOR_SLOTS:
                    key = c.get("equipped", {}).get("armor_" + slot)
                    item = ITEMS_DB.get(key, {}) if key else {}
                    if item.get("category") == "armor":
                        maximum = max(1, int(item.get("durability", 100)))
                        current = max(0, min(maximum, int(c.get("armor_durability", {}).get(key, maximum))))
                        missing = maximum-current
                        if missing: total += max(1, int(math.ceil(item.get("price",0)*0.20*missing/maximum)))
                return total
            repair_btn = ttk.Button(buttons, command=repair_equipped_armor)
            def refresh_repair_button():
                fee = current_repair_fee()
                repair_btn.config(text=f"Repair Equipped Armor - {fee:,} Zeni", state="normal" if fee > 0 and c.get("zeni",0) >= fee else "disabled")
            repair_btn.pack(side=tk.LEFT,padx=4); refresh_repair_button()
        ttk.Button(buttons,text="Close",command=win.destroy).pack(side=tk.RIGHT,padx=4)

    def open_ship_shop(self, npc_name):
        if not self.can_act():
            return
        c = self.char()
        win = tk.Toplevel(self.root)
        win.title(f"Starship Hangar — {npc_name}")
        win.geometry("540x360")
        win.configure(bg="#141b2b")
        ttk.Label(win, text=f"Your Zeni: {c['zeni']:,}", padding=8, foreground="#fbbf24").pack(anchor=tk.W)
        lb = tk.Listbox(win, height=10, bg="#101726", fg="#f8fafc", font=("Segoe UI", 9))
        lb.pack(fill=tk.BOTH, expand=True, padx=10, pady=4)
        s_keys = list(SHIPS.keys())
        for sk in s_keys:
            sh = SHIPS[sk]
            lb.insert(tk.END, f"{sh['name']} — {sh['price']:,} Zeni | {sh['desc']}")

        def buy_ship():
            sel = lb.curselection()
            if not sel:
                return
            sk = s_keys[sel[0]]
            sh = SHIPS[sk]
            if c["zeni"] < sh["price"]:
                messagebox.showwarning("Not Enough Zeni", f"Need {sh['price']:,} Zeni.")
                return
            c["zeni"] -= sh["price"]
            c["ship"] = sk
            self.save_state()
            self.push_client_state()
            self.refresh_all()
            self.log(f"Purchased {sh['name']} from {npc_name}!")
            win.destroy()

        ttk.Button(win, text="Buy Selected Ship", style="Accent.TButton", command=buy_ship).pack(pady=8)

    def _meets_skill_req(self, char, skill_name):
        sk = SKILLS_DB.get(skill_name, {})
        req = sk.get("req", {})
        stats = char["stats"]
        missing = []
        for k, val in req.items():
            if k in stats and stats[k] < val:
                missing.append(f"{k.upper()} {val}")
        return (len(missing) == 0), missing

    def open_trainer_dialog(self, npc_name):
        if not self.can_act():
            return
        c = self.char()
        nd = NPCS_DB[npc_name]
        win = tk.Toplevel(self.root)
        win.title(f"Master Training — {npc_name}")
        win.geometry("1120x620")
        win.minsize(1000, 560)
        win.configure(bg="#0c101a")
        ttk.Label(win, text=f"{npc_name} · MASTER TRAINING", font=("Segoe UI", 15, "bold"), foreground="#fbbf24", padding=12).pack(anchor=tk.W)
        ttk.Label(win, text=nd.get("greeting", "Choose a technique to study."), wraplength=700, padding=(12, 0, 12, 8), foreground="#94a3b8").pack(anchor=tk.W)
        pane = ttk.PanedWindow(win, orient=tk.HORIZONTAL)
        pane.pack(fill=tk.BOTH, expand=True, padx=12, pady=8)
        left = ttk.Frame(pane); right = ttk.LabelFrame(pane, text="Technique Details", padding=12)
        left.configure(width=440)
        pane.add(left, weight=2); pane.add(right, weight=3)
        teaches = nd.get("teaches", [])
        lb = tk.Listbox(left, width=56, height=18, bg="#101726", fg="#f8fafc", selectbackground="#f59e0b", selectforeground="#0f172a", font=("Segoe UI", 10), relief="flat")
        lb.pack(fill=tk.BOTH, expand=True)
        detail = tk.Text(right, height=12, wrap=tk.WORD, bg="#101726", fg="#e2e8f0", relief="flat", font=("Segoe UI", 10), padx=10, pady=10)
        detail.pack(fill=tk.BOTH, expand=True)
        for sk_name in teaches:
            ok, miss = self._meets_skill_req(c, sk_name)
            owned = "  ✓ LEARNED" if sk_name in c["skills"] else ("" if ok else "  · LOCKED")
            lb.insert(tk.END, f"{sk_name}{owned}")
        def show_skill(_event=None):
            sel=lb.curselection()
            if not sel: return
            name=teaches[sel[0]]; info=SKILLS_DB[name]; ok, miss=self._meets_skill_req(c,name)
            detail.configure(state=tk.NORMAL); detail.delete("1.0",tk.END)
            learn_price = max(1000, int(round(float(info.get("power", 1.0)) * 2500)))
            detail.insert(tk.END, f"{name}\n\n{info.get('desc','')}\n\nTYPE: {info.get('kind','').upper()}\nPOWER: {info.get('power',1):.2f}\nKI COST: {info.get('ki_cost',0)}\nSTAMINA COST: {info.get('stam_cost',0)}\nLEARNING FEE: {learn_price:,} Zeni\n\nREQUIREMENTS: " + ("Met" if ok else ", ".join(miss)) + ("\n\nAlready learned." if name in c["skills"] else "\n\nTechnique limit reached (10/10)." if len(c.get("skills", [])) >= 10 else "\n\nReady to learn." if ok else "\n\nRequirements not met."))
            detail.configure(state=tk.DISABLED)
        lb.bind("<<ListboxSelect>>", show_skill)
        if teaches: lb.selection_set(0); show_skill()

        def learn_sel():
            sel = lb.curselection()
            if not sel:
                return
            sk_name = teaches[sel[0]]
            if sk_name in c["skills"]:
                messagebox.showinfo("Already Known", f"You already know {sk_name}!", parent=win)
                return
            if len(c.get("skills", [])) >= 10:
                messagebox.showwarning("Technique Limit Reached", "You can learn a maximum of 10 Techniques. Forget a Technique before learning another.", parent=win)
                return
            ok, miss = self._meets_skill_req(c, sk_name)
            if not ok:
                messagebox.showwarning("Stat Requirements Not Met", f"You need: {', '.join(miss)} to learn {sk_name}.", parent=win)
                return
            learn_price = max(1000, int(round(float(SKILLS_DB.get(sk_name, {}).get("power", 1.0)) * 2500)))
            if int(c.get("zeni", 0)) < learn_price:
                messagebox.showwarning("Not Enough Zeni", f"Learning {sk_name} costs {learn_price:,} Zeni.", parent=win)
                return
            c["zeni"] = int(c.get("zeni", 0)) - learn_price
            c["skills"].append(sk_name)
            c.setdefault("skill_mastery", {})[sk_name] = 1
            if nd.get("gives_nimbus") and c["inventory"].get("nimbus_cloud", 0) == 0:
                c["inventory"]["nimbus_cloud"] = 1
                self.log("Korin also gifted you the Flying Nimbus (Kinto-un)!")
            self.save_state()
            self.push_client_state()
            self.refresh_all()
            self.log(f"{npc_name} taught you {sk_name} for {learn_price:,} Zeni!")
            win.destroy()

        ttk.Button(win, text="Learn Selected Technique", style="Accent.TButton", command=learn_sel).pack(pady=8)

    def guru_potential(self):
        if not self.can_act():
            return
        c = self.char()
        if c.get("guru_unlocked"):
            messagebox.showinfo("Potential Unlocked", "Grand Elder Guru has already awakened your dormant power!")
            return
        c["guru_unlocked"] = True
        for k in ("str", "vit", "ki", "spd"):
            c["stats"][k] = int(c["stats"][k] * 1.25) + 15
        self.save_state()
        self.push_client_state()
        self.refresh_all()
        self.log("Grand Elder Guru places his hand on your head — your dormant potential erupts (+25% base stats)!")

    def yemma_judge(self):
        if not self.can_act():
            return
        c = self.char()
        if c.get("alive", True):
            messagebox.showinfo("King Yemma", "You are currently alive! Return only if you fall in battle.")
            return
        c["alive"] = True
        c["hp"] = get_max_hp(c)
        c["ki_pool"] = get_max_ki(c)
        c["stamina_pool"] = get_max_stamina(c)
        c["hunger"] = 80
        c["thirst"] = 80
        c["sleep"] = 80
        dest = c.get("last_death_loc") or ("Earth", "West City")
        c["planet"], c["area"] = dest[0], dest[1]
        c["sub_area"] = None
        self.save_state()
        self.push_client_state()
        self.refresh_all()
        self.log(f"King Yemma stamps your soul file and restores you to life at {c['area']} on {c['planet']}!")

    def absorb_npc(self, npc_name):
        messagebox.showinfo("Bio-Android Technique", "Use Absorb with Tail in combat. It can absorb a target only after reducing them below 10% of their maximum HP.")

    def toggle_train_mode(self):
        if not self.has_created_char:
            return
        c = self.char()
        if not self.is_training:
            if not self.can_act():
                return
            if not self._is_training_spot(c):
                messagebox.showwarning("Cannot Train Here", "You can only train in designated training areas or a home/ship equipped with a Gravitron!")
                return
            if c.get("alive", True) and (c["hunger"] <= 10 or c["thirst"] <= 10 or c["sleep"] <= 10):
                messagebox.showwarning("Too Exhausted to Train", "Hunger, Thirst, and Fatigue must all be above 10% to start training!")
                return
            self.is_training = True
            self.last_train_tick = time.time()
            self.log(f"{c['name']} began continuous training (ticks every 5s; stops automatically if Hunger, Thirst, or Fatigue hits <=10%).")
        else:
            self.is_training = False
            self.log(f"{c['name']} stopped training.")
        self.refresh_all()

    def _perform_training_tick(self):
        c = self.char()
        if not self._is_training_spot(c):
            self.is_training = False
            return

        if c.get("alive", True) and (c["hunger"] <= 10 or c["thirst"] <= 10 or c["sleep"] <= 10):
            self.is_training = False
            self.log("Training stopped automatically because Hunger, Thirst, or Fatigue reached 10% or below.")
            return

        eff_g = self._get_effective_training_gravity(c)
        eq_kg = get_equipped_weight_kg(c)
        pl = compute_pl(c, ignore_suppression=True)

        ideal_pl_cap = max(2500.0, (eff_g ** 2.2) * 3500.0)
        if eff_g <= 1.0:
            grav_mult = 1.0
        else:
            ratio = pl / ideal_pl_cap
            if ratio <= 1.0:
                grav_mult = 1.0 + math.log2(eff_g) * 0.75
            else:
                taper = max(0.25, 1.0 / (1.0 + math.log10(ratio) * 0.9))
                grav_mult = 1.0 + (math.log2(eff_g) * 0.75 * taper)

        # Gravity increases the effective load of weighted clothing. Weight load has
        # its own PL sweet spot, with a slightly stronger base curve and diminishing
        # returns when the effective load is beyond the fighter's current capacity.
        effective_weight = eq_kg * eff_g
        if effective_weight > 0:
            ideal_weight_pl = max(2500.0, 3500.0 * ((effective_weight / 1000.0) ** 2.2))
            weight_ratio = pl / ideal_weight_pl
            weight_taper = 1.0 if weight_ratio <= 1.0 else max(0.20, 1.0 / (1.0 + math.log10(weight_ratio) * 0.85))
            weight_mult = 1.0 + max(0.0, (math.log10(effective_weight + 10.0) - 1.0) * 0.50) * weight_taper
        else:
            weight_mult = 1.0

        xp_gain = max(6, int(round(14 * grav_mult * weight_mult * get_xp_bonus(c))))
        stat_gain = max(1, int(round(1 * grav_mult * weight_mult * RACES.get(c["race"], {}).get("train_pl_mult", 1.0))))

        c["stats"]["str"] += stat_gain
        c["stats"]["vit"] += stat_gain
        c["stats"]["ki"] += stat_gain
        c["stats"]["spd"] += max(1, int(round(stat_gain * (1.15 if eq_kg > 0 else 1.0))))

        if c.get("active_transform"):
            self.advance_transform_mastery(c, c["active_transform"], 2)

        self.grant_xp(c, xp_gain)

        drain_mult = 1.0 + (0.25 if eff_g >= 10.0 else 0.0) + (0.15 if eq_kg >= 500 else 0.0)
        c["hunger"] = max(0, c["hunger"] - 2.0 * drain_mult)
        c["thirst"] = max(0, c["thirst"] - 2.5 * drain_mult)
        c["sleep"] = max(0, c["sleep"] - 2.0 * drain_mult)
        c["hygiene"] = max(0, float(c.get("hygiene",100)) - 0.65 * drain_mult)

        self.log(
            f"[Training Tick] +{xp_gain} XP, +{stat_gain} All Stats ({eff_g:.1f}xG, {eq_kg:,}kg weights) | "
            f"H:{int(c['hunger'])}% T:{int(c['thirst'])}% F:{int(c['sleep'])}%"
        )

        if c.get("alive", True) and (c["hunger"] <= 10 or c["thirst"] <= 10 or c["sleep"] <= 10):
            self.is_training = False
            self.log("Training stopped automatically: Hunger, Thirst, or Fatigue dropped to 10% or below!")

        self.save_state()
        self.push_client_state()

    def toggle_rest_mode(self):
        if not self.has_created_char:
            return
        if self.is_training:
            self.is_training = False
        c = self.char()
        if not self.is_resting:
            if not self.can_act():
                return
            self.is_resting = True
            if self._area_has_bed(c):
                self.log(f"{c['name']} lies down in a bed to sleep and recover HP, Ki, Stamina & Fatigue.")
            else:
                self.log(f"{c['name']} sits down to rest and recover HP, Ki, Stamina & Fatigue.")
        else:
            self.is_resting = False
            self.log(f"{c['name']} stood back up.")
        self.save_state()
        self.refresh_all()

    def toggle_transform(self):
        if not self.can_act():
            return
        c = self.char()
        pick = self.tf_combo.get()
        self.pending_combo.pop("transform", None)
        if not pick or pick == "Base":
            c["active_transform"] = None
            self.log(f"{c['name']} reverted to Base form.")
        else:
            tf_name = pick.split(" [")[0]
            if tf_name == "Great Ape (Oozaru)":
                moon_active, _moon_rem, _moon_phase = self.get_lunar_phase_info(planet=c.get("planet", "Earth"))
                if c.get("race") != "Saiyan" or not moon_active:
                    messagebox.showinfo("Oozaru Unavailable", "Great Ape (Oozaru) can only be activated by a Saiyan while the Full Moon is visible on Earth.")
                    self.refresh_all()
                    return
            c["active_transform"] = tf_name
            if c.get("transform_mastery", {}).get(tf_name, 0) == 0:
                c["transform_mastery"][tf_name] = 1
            self.log(f"{c['name']} transformed into {tf_name}!")
        self.save_state()
        self.push_client_state()
        self.refresh_all()

    def alloc_stat(self, st_key):
        if not self.can_act():
            return
        c = self.char()
        if c["stat_points"] <= 0:
            return
        c["stat_points"] -= 1
        c["stats"][st_key] += 2
        self.save_state()
        self.push_client_state()
        self.refresh_all()

    def grant_xp(self, char, amount):
        char["xp"] += amount
        leveled = False
        while char["xp"] >= char["level"] * 100:
            char["xp"] -= char["level"] * 100
            char["level"] += 1
            char["stat_points"] += 3
            leveled = True
        if leveled:
            self.log(f"LEVEL UP! {char['name']} reached Level {char['level']} (+3 Stat Points)!")

    def summon_dragon_dialog(self):
        if not self.can_act():
            return
        c = self.char()
        has_earth = self._count_player_db_set(c, "earth") == 7
        has_namek = self._count_player_db_set(c, "namek") == 7
        if not has_earth and not has_namek:
            messagebox.showinfo("Dragon Balls", "You must gather all 7 Earth Dragon Balls or all 7 Namekian Dragon Balls in your inventory first!")
            return

        db_set = "namek" if has_namek else "earth"
        dragon_name = "Porunga (Namekian Eternal Dragon)" if db_set == "namek" else "Shenron (Earth Eternal Dragon)"
        wishes_remaining = 3 if db_set == "namek" else 1

        win = tk.Toplevel(self.root)
        win.title(f"Summon {dragon_name}")
        win.geometry("540x420")
        win.configure(bg="#0c101a")
        win.protocol("WM_DELETE_WINDOW", lambda: None)

        state_w = {"rem": wishes_remaining}
        hdr = ttk.Label(
            win,
            text=f"THE SKY TURNS PITCH BLACK!\n{dragon_name} rises before {c['name']}!\nWishes Remaining: {state_w['rem']}",
            font=("Segoe UI", 11, "bold"),
            foreground="#fbbf24",
            justify=tk.CENTER,
            padding=10,
        )
        hdr.pack()

        def finish_dragon():
            for star in range(1, 8):
                k = f"{db_set}_db_{star}"
                if c["inventory"].get(k, 0) > 0:
                    c["inventory"][k] -= 1
            inactive_until = time.time() + (2 * 60 * 60)
            db_obj = self.state.setdefault("dragonballs", {}).setdefault(db_set, {})
            db_obj["locations"] = {}
            db_obj["pending_scatter"] = True
            db_obj["inactive_until"] = inactive_until
            db_obj["spread_until"] = inactive_until
            self.save_state()
            self.push_client_state()
            self.refresh_all()
            self.log(f"{dragon_name} vanished! The {db_set.title()} Dragon Balls are dormant for 2 hours before scattering and becoming findable again.")
            win.destroy()

        def consume_wish():
            state_w["rem"] -= 1
            if state_w["rem"] <= 0:
                finish_dragon()
            else:
                hdr.config(text=f"{dragon_name} awaits your next command!\nWishes Remaining: {state_w['rem']}")

        def wish_restore_planet():
            destroyed_planets = [p for p, d in self.state.get("planet_destroyed", {}).items() if d.get("destroyed")]
            damaged_areas = [k for k, d in self.state.get("world_damage", {}).items() if d.get("destroyed")]
            if not destroyed_planets and not damaged_areas:
                messagebox.showinfo("No Destroyed Worlds", "No planets or areas are currently destroyed!", parent=win)
                return
            for p in destroyed_planets:
                self.state["planet_destroyed"][p] = {"destroyed": False}
            for k in damaged_areas:
                self.state["world_damage"][k] = {"destroyed": False}
            self.log(f"[Wish Granted] {dragon_name} restored all destroyed planets and areas back to pristine condition!")
            consume_wish()

        def wish_restore_character():
            dead_chars = [ch for ch in self.state.get("characters", []) if not ch.get("alive", True)]
            if not dead_chars:
                messagebox.showinfo("No Deceased Characters", "There are no deceased player characters to revive!", parent=win)
                return
            names = [ch["name"] for ch in dead_chars]
            pick = simpledialog.askstring("Restore A Character", f"Enter character name to revive ({', '.join(names)}):", parent=win)
            target = next((ch for ch in dead_chars if ch["name"].lower() == (pick or "").strip().lower()), dead_chars[0])
            target["alive"] = True
            target["hp"] = get_max_hp(target)
            target["ki_pool"] = get_max_ki(target)
            target["stamina_pool"] = get_max_stamina(target)
            target["hunger"] = 85
            target["thirst"] = 85
            target["sleep"] = 85
            dest = target.get("last_death_loc") or ("Earth", "West City")
            target["planet"], target["area"] = dest[0], dest[1]
            target["sub_area"] = None
            self.log(f"[Wish Granted] {dragon_name} revived {target['name']} at {target['area']} on {target['planet']}!")
            consume_wish()

        def wish_reset_zenkai():
            if c.get("race") != "Saiyan":
                messagebox.showinfo("Saiyan Wish Only", "Only a Saiyan can wish to rekindle their Zenkai potential.", parent=win); return
            if int(c.get("zenkai_uses", 0)) <= 0:
                messagebox.showinfo("Zenkai Fully Charged", "Your Zenkai potential has not been exhausted.", parent=win); return
            c["zenkai_uses"] = 0
            self.log(f"[Wish Granted] {dragon_name} restored {c['name']}'s dormant Zenkai potential!")
            consume_wish()

        def wish_zeni():
            c["zeni"] += 10000
            self.log(f"[Wish Granted] 10,000 Zeni materialized before {c['name']}!")
            consume_wish()

        def wish_stat_boost():
            for st in ("str", "vit", "ki", "spd"):
                c["stats"][st] = max(c["stats"][st] + 2, int(round(c["stats"][st] * 1.10)))
            self.log(f"[Wish Granted] {dragon_name} surged {c['name']}'s STR, VIT, KI, and SPD by +10%!")
            consume_wish()

        def wish_race_change():
            races_list = list(RACES.keys())
            pick = simpledialog.askstring("Wish for Race Change", f"Enter new race ({', '.join(races_list)}):", parent=win)
            chosen = next((r for r in races_list if r.lower() == (pick or "").strip().lower()), None)
            if not chosen:
                messagebox.showwarning("Invalid Race", "Please enter a valid race name from the list.", parent=win)
                return
            c["race"] = chosen
            c["active_transform"] = None
            c["racials"] = list(RACES[chosen]["racials"])
            c["gender"] = RACES[chosen]["genders"][0]
            c["transform_mastery"] = {t[0]: 0 for t in RACES[chosen].get("transforms", [])}
            self.log(f"[Wish Granted] Porunga transformed {c['name']}'s race into {chosen}!")
            consume_wish()

        ttk.Button(win, text="1. Restore A Planet (Restores destroyed planets & areas)", command=wish_restore_planet).pack(fill=tk.X, padx=18, pady=5)
        ttk.Button(win, text="2. Restore A Character (Revives dead player at death location)", command=wish_restore_character).pack(fill=tk.X, padx=18, pady=5)
        ttk.Button(win, text="3. Wish for 10,000 Zeni", command=wish_zeni).pack(fill=tk.X, padx=18, pady=5)
        if c.get("race") == "Saiyan":
            ttk.Button(win, text="Wish: Restore Zenkai Potential (Saiyan Only)", style="Accent.TButton", command=wish_reset_zenkai).pack(fill=tk.X, padx=18, pady=5)
        ttk.Button(win, text="4. Wish for a 10% Boost in All Stats", style="Accent.TButton", command=wish_stat_boost).pack(fill=tk.X, padx=18, pady=5)
        if db_set == "namek":
            ttk.Button(win, text="5. Wish for a Race Change (Porunga Exclusive)", style="Accent.TButton", command=wish_race_change).pack(fill=tk.X, padx=18, pady=5)

    def initiate_area_destruction(self):
        if not self.can_act():
            return
        c = self.char()
        p_name, a_name = c["planet"], c["area"]
        if PLANETS[p_name].get("is_otherworld"):
            messagebox.showwarning("Restricted", "You cannot destroy realms of Otherworld.")
            return
        if not messagebox.askyesno(
            "Confirm Area Destruction",
            f"Are you sure you want to charge a planet-scorching blast to DESTROY {a_name} on {p_name}?\n\n"
            f"Others will have {DESTRUCTION_GRACE_SECONDS}s to stop you or evacuate!"
        ):
            return
        self.state["world_damage"][f"{p_name}:{a_name}"] = {
            "pending_ts": time.time() + DESTRUCTION_GRACE_SECONDS,
            "destroyed": False,
            "attacker": c["name"],
        }
        self.save_state()
        self.push_client_state()
        self.refresh_all()
        self.log(f"CATACLYSM WARNING! {c['name']} is charging a massive blast to DESTROY {a_name} on {p_name} ({DESTRUCTION_GRACE_SECONDS}s)!")

    def initiate_planet_destruction(self):
        if not self.can_act():
            return
        c = self.char()
        p_name = c["planet"]
        if PLANETS[p_name].get("is_otherworld"):
            messagebox.showwarning("Restricted", "You cannot destroy Otherworld.")
            return
        if not messagebox.askyesno(
            "Confirm Planet Destruction",
            f"WARNING: Are you 100% sure you want to charge a core-shattering attack to OBLITERATE PLANET {p_name.upper()}?\n\n"
            f"Every area on {p_name} will be wiped out in {DESTRUCTION_GRACE_SECONDS}s unless you are defeated!"
        ):
            return
        self.state["planet_destroyed"][p_name] = {
            "pending_ts": time.time() + DESTRUCTION_GRACE_SECONDS,
            "destroyed": False,
            "attacker": c["name"],
        }
        self.save_state()
        self.push_client_state()
        self.refresh_all()
        self.log(f"APOCALYPSE WARNING! {c['name']} is charging a core-buster to DESTROY PLANET {p_name.upper()} ({DESTRUCTION_GRACE_SECONDS}s)!")

    def run_story_saga_step(self):
        if not self.can_act():
            return
        c = self.char()
        active_sid = c.get("active_saga_id", "raditz")
        saga_idx = next((i for i, s in enumerate(STORY_SAGAS) if s["id"] == active_sid), 0)
        saga = STORY_SAGAS[saga_idx]
        _era = int(saga.get("required_age", 761))
        _world_age = world_calendar(self.state, "Earth")["age_year"]
        if _world_age < _era:
            messagebox.showinfo("Saga Era Locked", f"{saga['name']} does not begin until Age {_era}. The current era is Age {_world_age}.")
            return

        if c["planet"] != saga["req_planet"] or c["area"] != saga["req_area"]:
            messagebox.showinfo(
                "Saga Location",
                f"Active Saga: {saga['name']}\nTravel to {saga['req_area']} on {saga['req_planet']} to start or advance this saga!"
            )
            return

        st_idx = c.get("saga_stage_index", 0)
        if st_idx >= len(saga["stages"]):
            st_idx = 0
            c["saga_stage_index"] = 0

        stage = saga["stages"][st_idx]
        _stage_area=stage.get("req_area",saga["req_area"])
        if c["area"] != _stage_area:
            messagebox.showinfo("Saga Location",f"This encounter takes place at {_stage_area} on {c['planet']}. Travel there before proceeding.")
            return
        self.log(f"[{saga['name']} — Stage {st_idx + 1}/{len(saga['stages'])}] {stage['intro']}")

        allies = []
        for pm_name in self.party_members:
            pm_ch = next((x for x in self.state["characters"] if x["name"] == pm_name and x.get("alive", True)), None)
            if pm_ch and pm_ch["planet"] == c["planet"] and pm_ch["area"] == c["area"]:
                allies.append(pm_ch)

        def on_saga_stage_win():
            c["saga_stage_index"] = st_idx + 1
            if c["saga_stage_index"] >= len(saga["stages"]):
                c["saga_stage_index"] = 0
                if saga["name"] not in c["completed_sagas"]:
                    c["completed_sagas"].append(saga["name"])
                if saga_idx + 1 > c.get("saga_index", 0):
                    c["saga_index"] = min(len(STORY_SAGAS), saga_idx + 1)
                if c["saga_index"] < len(STORY_SAGAS):
                    c["active_saga_id"] = STORY_SAGAS[c["saga_index"]]["id"]
                c["zeni"] += saga["reward_zeni"]
                self.grant_xp(c, saga["reward_xp"])
                _saga_tier = max(4, min(10, 4 + saga_idx))
                _saga_set = random.choice(list(ARMOR_SETS))
                _saga_rewards = [k for k in ARMOR_ITEM_KEYS[_saga_set] if ITEMS_DB[k]["armor_tier"] == _saga_tier]
                if _saga_rewards:
                    _armor_reward = random.choice(_saga_rewards)
                    c.setdefault("inventory", {})[_armor_reward] = c.setdefault("inventory", {}).get(_armor_reward, 0) + 1
                    c.setdefault("armor_durability", {}).setdefault(_armor_reward, ITEMS_DB[_armor_reward]["durability"])
                    self.log(f"SAGA ARMOR REWARD: {ITEMS_DB[_armor_reward]['name']} (Tier {_saga_tier}).")
                _reward_allies=list(allies)
                if self.net_role=="host":
                    _requester=getattr(self,"_battle_requester_session",None) or "host"
                    _party=next((p for leader,p in self.net_parties.items() if leader==_requester or _requester in p.get("members",[])),{})
                    _session_ids=set(_party.get("members",[]))
                    if _party.get("leader") and _party.get("leader")!=_requester: _session_ids.add(_party.get("leader"))
                    for _member in self.state.get("characters",[]):
                        if _member is c or _member in _reward_allies: continue
                        if _member.get("owner_session_id") in _session_ids and _member.get("alive",True) and _member.get("planet")==c.get("planet") and _member.get("area")==c.get("area"):
                            _reward_allies.append(_member)
                for ally in _reward_allies:
                    ally["zeni"] += int(saga["reward_zeni"] * 0.5)
                    self.grant_xp(ally, int(saga["reward_xp"] * 0.5))
                self.log(f"SAGA COMPLETED: {saga['name']}! Earned {saga['reward_zeni']:,} Zeni & {saga['reward_xp']:,} XP!")
            else:
                nxt_name = saga["stages"][c["saga_stage_index"]]["name"]
                self.log(f"Stage cleared! Use the Saga tab to face {nxt_name}.")
            self.save_state()
            self.push_client_state()
            self.refresh_all()

        _stage_enemies=stage.get("enemies") or [{"name":stage["name"],"pl":int(stage["pl"]*stage.get("mult",1.0)),"phases":stage.get("phases",[])}]
        self.start_combat(
            [{**enemy,"is_npc":True,"is_saga":True} for enemy in _stage_enemies],
            extra_player_allies=allies,
            lethal=bool(stage.get("lethal", True)),
            on_victory_cb=on_saga_stage_win,
        )

    def _make_combatant_from_char(self, ch, side="team_a", is_user_controlled=False):
        eff = get_effective_stats(ch)
        pl = compute_pl(ch, ignore_suppression=True)
        return {
            "id": f"player:{ch.get('owner_session_id', self.net_session_id)}:{ch['name']}",
            "owner_session_id": ch.get("owner_session_id", self.net_session_id),
            "player_uid": ch.get("player_uid"),
            "character_uid": ch.get("character_uid"),
            "name": ch["name"],
            "race": ch.get("race", ""),
            "side": side,
            "is_player": True,
            "is_user_controlled": is_user_controlled,
            "char_ref": ch,
            "pl": pl,
            "base_pl": pl,
            "spd": eff["spd"],
            "str": eff["str"],
            "ki_stat": eff["ki"],
            "vit": eff["vit"],
            "hp": max(1, int(ch["hp"])),
            "max_hp": get_max_hp(ch),
            "ki": max(0, int(ch["ki_pool"])),
            "max_ki": get_max_ki(ch),
            "stam": max(0, int(ch["stamina_pool"])),
            "max_stam": get_max_stamina(ch),
            # The main HUD's Fatigue meter is stored in the character's "sleep" field.
            # Keep the combat meter tied to that same persisted value.
            "fatigue": max(0, min(100, int(ch.get("sleep", 100)))),
            "max_fatigue": 100,
            "skills": list(ch.get("skills", ["Punch", "Kick"])),
            "mastery": dict(ch.get("skill_mastery", {})),
            "stunned": False,
            "cooldowns": {},
            "evasion_turns": 0,
            "afterimage_turns": 0,
            "suppressed": False,
            "combat_power_mult": 1.0,
            "racial_buff_mult": 1.0, "rage_stacks": 0, "warrior_pride_active": False, "keen_sight_active": False, "keen_sight_used": False,
            "portrait_path": ch.get("portrait_path", ""),
        }

    def _make_combatant_from_enemy(self, enemy_spec, idx=0, side="team_b"):
        e_pl = max(10, int(enemy_spec["pl"]))
        scale = max(10, int(e_pl * 0.25))
        e_skills = list(NPCS_DB.get(enemy_spec["name"], {}).get("skills", ["Punch", "Kick", "Ki Blast Volley", "Kamehameha"]))
        if e_pl >= 5000:
            e_skills += ["Galick Gun", "Death Beam"]
        if e_pl >= 50000:
            e_skills += ["Big Bang Attack", "Super Kamehameha"]
        p_img = generate_portrait_image(f"enemy:{enemy_spec['name']}", os.path.join("portraits", f"enemy_{idx}_{enemy_spec['name'].replace(' ', '_')}.png"))
        display_enemy_name = re.sub(r"\s*\(PL:?\s*[\d,]+\)", "", enemy_spec["name"], flags=re.I).strip()
        return {
            "id": f"enemy:{idx}:{enemy_spec['name']}",
            "name": display_enemy_name,
            "race": enemy_spec.get("race", NPCS_DB.get(enemy_spec["name"], {}).get("race", "")),
            "side": side,
            "is_player": False,
            "is_user_controlled": False,
            "spec": enemy_spec,
            "saga_phases": list(enemy_spec.get("phases", [])),
            "saga_phase_index": 0,
            "pl": e_pl,
            "base_pl": e_pl,
            "spd": scale,
            "str": scale,
            "ki_stat": scale,
            "vit": scale,
            "hp": max(100, int(e_pl * 1.4)),
            "max_hp": max(100, int(e_pl * 1.4)),
            "ki": max(200, int(scale * 1.2)),
            "max_ki": max(200, int(scale * 1.2)),
            "stam": max(200, int(scale * 1.2)),
            "max_stam": max(200, int(scale * 1.2)),
            "fatigue": max(0, min(100, int(enemy_spec.get("fatigue", 100)))),
            "max_fatigue": 100,
            "skills": e_skills,
            "mastery": {s: 35 for s in e_skills},
            "stunned": False,
            "cooldowns": {},
            "evasion_turns": 0,
            "afterimage_turns": 0,
            "suppressed": False,
            "combat_power_mult": 1.0,
            "racial_buff_mult": 1.0, "rage_stacks": 0, "warrior_pride_active": False, "keen_sight_active": False, "keen_sight_used": False,
            "portrait_path": p_img,
        }

    def start_combat(self, enemy_specs, extra_player_allies=None, lethal=True, on_victory_cb=None):
        if not self.can_act(): return
        if self.net_role == "client":
            self._net_send(self.net_sock, {"type":"start_battle", "enemies":enemy_specs, "lethal":bool(lethal)})
            return
        if self.active_battle is not None:
            messagebox.showinfo("Combat In Progress", "A battle is already underway! Opening the combat window.")
            self.open_combat_window()
            return

        self.is_training = False
        c = self.char()
        combatants = [self._make_combatant_from_char(c, side="team_a", is_user_controlled=True)]
        if extra_player_allies:
            for ally in extra_player_allies:
                if ally["name"] != c["name"]:
                    combatants.append(self._make_combatant_from_char(ally, side="team_a", is_user_controlled=False))
        # Connected party members in the same area join as independently controlled combatants.
        if self.net_role == "host":
            requester = getattr(self, "_battle_requester_session", None) or "host"
            party = next((p for leader,p in self.net_parties.items() if leader == requester or requester in p.get("members", [])), {"members": []})
            party_ids = list(party.get("members", [])) + ([party.get("leader")] if party.get("leader") != requester else [])
            for sid in party_ids:
                member_name = self.net_players.get(sid, {}).get("character_name")
                ally = next((x for x in self.state["characters"] if x.get("owner_session_id") == sid and x.get("alive", True) and (not member_name or x.get("name") == member_name)), None)
                if ally and ally.get("planet") == c.get("planet") and ally.get("area") == c.get("area"):
                    if not any(x.get("owner_session_id") == sid for x in combatants):
                        ally_cmb = self._make_combatant_from_char(ally, side="team_a", is_user_controlled=True)
                        ally_cmb["id"] = f"player:{sid}:{ally['name']}"
                        combatants.append(ally_cmb)

        for i, espec in enumerate(enemy_specs):
            combatants.append(self._make_combatant_from_enemy(espec, idx=i, side="team_b"))

        title = f"{c['name']} vs {', '.join(e['name'] for e in enemy_specs)}"
        self.active_battle = {
            "battle_id": uuid.uuid4().hex,
            "initiator_session_id": getattr(self, "_battle_requester_session", None) or self.net_session_id,
            "initiator_player_uid": c.get("player_uid"),
            "initiator_character_uid": c.get("character_uid"),
            "title": title,
            "planet": c["planet"],
            "area": c["area"],
            "saga_id": c.get("active_saga_id"),
            "saga_stage_index": int(c.get("saga_stage_index",0)),
            "saga_stage_script": next((st.get("script") for sg in STORY_SAGAS if sg.get("id")==c.get("active_saga_id") for st_i,st in enumerate(sg.get("stages",[])) if st_i==int(c.get("saga_stage_index",0))), None),
            "saga_script_state": {},
            "lethal": lethal,
            "round": 1,
            "combatants": combatants,
            "turn_order": [],
            "turn_idx": 0,
            "actions_left": 3,
            "incoming_attacks": {},
            "on_victory_cb": on_victory_cb,
            "combat_log": [f"=== ROUND 1 BEGINS: {title} ==="],
        }
        self._begin_combat_round()
        self.refresh_all()
        self.open_combat_window()
        self.broadcast_state_to_clients()

    def _local_player_accepts_challenge(self, target_name, lethal):
        result = {"accepted": False}
        dlg = tk.Toplevel(self.root)
        dlg.title("PvP Challenge")
        dlg.geometry("460x230")
        dlg.configure(bg="#0c101a")
        dlg.transient(self.root)
        dlg.grab_set()
        mode = "FIGHT TO THE DEATH" if lethal else "FRIENDLY SPAR"
        ttk.Label(dlg, text="PLAYER CHALLENGE", font=("Segoe UI", 16, "bold"), foreground="#fbbf24", padding=12).pack()
        ttk.Label(dlg, text=f"{target_name}, you have been challenged to a {mode.lower()}.\n\nAccept or decline this challenge?", justify=tk.CENTER, padding=12).pack(fill=tk.X)
        row=ttk.Frame(dlg,padding=10);row.pack()
        def choose(value): result["accepted"]=value; dlg.destroy()
        ttk.Button(row,text="Accept Challenge",style="Accent.TButton",command=lambda:choose(True)).pack(side=tk.LEFT,padx=6)
        ttk.Button(row,text="Decline",command=lambda:choose(False)).pack(side=tk.LEFT,padx=6)
        dlg.protocol("WM_DELETE_WINDOW",lambda:choose(False))
        self.root.wait_window(dlg)
        return result["accepted"]

    def fight_player(self, target_ch, lethal=False):
        if not self.can_act():
            return
        if self.active_battle is not None:
            self.open_combat_window()
            return
        if not messagebox.askyesno("Challenge Fighter", f"Send a {'fight to the death' if lethal else 'friendly spar'} challenge to {target_ch['name']}?"):
            return
        if self.net_role == "client":
            target = next((x for x in self.state.get("characters", []) if x.get("name") == target_ch.get("name")), None)
            sid = target.get("owner_session_id") if target else None
            if sid:
                self._net_send(self.net_sock,{"type":"pvp_challenge","target_session_id":sid,"lethal":bool(lethal)})
                self.log(f"Sent a PvP challenge to {target_ch['name']}.")
            else:
                messagebox.showinfo("Challenge", "That fighter is not an online player.")
            return
        if self.net_role == "host":
            target = next((x for x in self.state.get("characters", []) if x.get("name") == target_ch.get("name")), None)
            sid = target.get("owner_session_id") if target else None
            if sid and sid != "host":
                invite_id=uuid.uuid4().hex
                self.net_pending_challenges[invite_id]={"from":"host","to":sid,"lethal":bool(lethal)}
                self._send_to_session(sid,{"type":"pvp_challenge","challenge_id":invite_id,"from_name":self.char()["name"],"lethal":bool(lethal)})
                return
        if not self._local_player_accepts_challenge(target_ch["name"], lethal):
            self.log(f"{target_ch['name']} declined the challenge.")
            return
        self.is_training = False
        c = self.char()
        c1 = self._make_combatant_from_char(c, side="team_a", is_user_controlled=True)
        c2 = self._make_combatant_from_char(target_ch, side="team_b", is_user_controlled=True)
        title = f"{c['name']} vs {target_ch['name']} ({'Lethal' if lethal else 'Spar'})"
        self.active_battle = {
            "battle_id": uuid.uuid4().hex,
            "initiator_session_id": c.get("owner_session_id", self.net_session_id),
            "initiator_player_uid": c.get("player_uid"),
            "initiator_character_uid": c.get("character_uid"),
            "title": title,
            "planet": c["planet"],
            "area": c["area"],
            "lethal": lethal,
            "round": 1,
            "combatants": [c1, c2],
            "turn_order": [],
            "turn_idx": 0,
            "actions_left": 3,
            "incoming_attacks": {},
            "on_victory_cb": None,
            "combat_log": [f"=== ROUND 1 BEGINS: {title} ==="],
        }
        self._begin_combat_round()
        self.refresh_all()
        self.open_combat_window()

    def join_active_battle(self, stance="ally_players"):
        if self.net_role == "client":
            side = "team_a" if stance == "ally_players" else ("team_b" if stance == "ally_enemies" else f"ffa_{self.net_session_id}")
            self._net_send(self.net_sock,{"type":"join_battle","side":side})
            return
        if not self.active_battle: return
        c = self.char()
        b = self.active_battle
        if any(cmb["name"] == c["name"] for cmb in b["combatants"]):
            self.open_combat_window()
            return
        if stance == "ally_players":
            side = "team_a"
        elif stance == "ally_enemies":
            side = "team_b"
        else:
            side = f"ffa_{c['name']}"
        new_cmb = self._make_combatant_from_char(c, side=side, is_user_controlled=True)
        b["combatants"].append(new_cmb)
        b["turn_order"].append(new_cmb["id"])
        b["combat_log"].append(f">>> {c['name']} joined the battle on side [{side}]!")
        self.log(f"{c['name']} joined the ongoing battle ({stance})!")
        self.refresh_all()
        self.open_combat_window()

    def _begin_combat_round(self):
        b = self.active_battle
        if not b:
            return
        _exhibition_until=b.get("saga_script_state",{}).get("exhibition_until_round")
        if _exhibition_until is not None and int(b.get("round",1)) > int(_exhibition_until):
            _cell=next((x for x in b.get("combatants",[]) if x.get("spec",{}).get("script_role")=="perfect_cell_exhibition" and x.get("hp",0)>0),None)
            if _cell:
                _cell["hp"]=0
                b["combat_log"].append("Cell ends the exhibition and departs, leaving the Cell Games announcement hanging over the world.")
                if self._check_combat_end(): return
        for _cmb in b.get("combatants", []):
            if _cmb.get("hp", 0) <= 0: continue
            _race = _cmb.get("race")
            if _race == "Earthling":
                _gain = max(1, int(_cmb.get("max_ki", 1) * 0.05))
                _cmb["ki"] = min(_cmb.get("max_ki", 1), _cmb.get("ki", 0) + _gain)
                b["combat_log"].append(f"{_cmb['name']} steadies their breathing and restores {_gain:,} Ki through Martial Ingenuity.")
            if _race == "Half-Saiyan" and int(b.get("round", 1)) % 2 == 0:
                if not _cmb.get("rage_base_stats"):
                    _cmb["rage_base_stats"] = {k: int(_cmb.get(k, 1)) for k in ("str", "vit", "ki_stat", "spd")}
                _cmb["rage_stacks"] = min(5, int(_cmb.get("rage_stacks", 0)) + 1)
                _cmb["racial_buff_mult"] = 1.0 + 0.05 * _cmb["rage_stacks"]
                for _st in ("str", "vit", "ki_stat", "spd"):
                    _cmb[_st] = max(1, int(round(_cmb["rage_base_stats"][_st] * _cmb["racial_buff_mult"])))
                b["combat_log"].append(f"{_cmb['name']}'s Rage Surge intensifies! Stack {_cmb['rage_stacks']}/5 (+{_cmb['rage_stacks']*5}% stats).")
        alive_cmbs = [x for x in b["combatants"] if x["hp"] > 0]
        alive_cmbs.sort(key=lambda x: x["spd"], reverse=True)
        b["turn_order"] = [x["id"] for x in alive_cmbs]
        b["turn_idx"] = 0
        b["actions_left"] = 3
        b["combat_log"].append(f"--- Round {b['round']} Turn Order (Fastest First): {' -> '.join(x['name'] for x in alive_cmbs)} ---")
        self._advance_to_next_valid_turn()

    def _get_current_turn_combatant(self):
        b = self.active_battle
        if not b or not b["turn_order"]:
            return None
        if b["turn_idx"] >= len(b["turn_order"]):
            return None
        cid = b["turn_order"][b["turn_idx"]]
        return next((x for x in b["combatants"] if x["id"] == cid and x["hp"] > 0), None)

    def _advance_to_next_valid_turn(self):
        b = self.active_battle
        if not b:
            return
        while b["turn_idx"] < len(b["turn_order"]):
            cur = self._get_current_turn_combatant()
            if cur is None:
                b["turn_idx"] += 1
                continue
            b["actions_left"] = 3
            self._tick_combat_cooldowns(cur)
            for _effect_name, _effect in list(cur.setdefault("status_effects", {}).items()):
                if int(_effect.get("turns", 0)) < 0:
                    continue
                _effect["turns"] = max(0, int(_effect.get("turns", 0)) - 1)
                if _effect["turns"] <= 0:
                    if _effect_name == "Power Up":
                        _mult = max(1.001, float(_effect.get("multiplier", 1.10)))
                        for _stat_key in ("str","spd","ki_stat","vit"):
                            cur[_stat_key] = max(1, int(round(cur.get(_stat_key,1) / _mult)))
                        cur["pl"] = max(1, int(round(cur.get("pl",1) / _mult)))
                        cur["base_pl"] = max(1, int(round(cur.get("base_pl",1) / _mult)))
                    cur["status_effects"].pop(_effect_name, None)
            if cur.get("evasion_turns", 0) > 0:
                cur["evasion_turns"] -= 1
                if cur["evasion_turns"] == 0 and cur.get("multi_form_penalty"):
                    cur["combat_power_mult"] = min(1.75, cur.get("combat_power_mult", 1.0) / 0.85)
                    cur["multi_form_penalty"] = False
            if cur.get("afterimage_turns", 0) > 0:
                cur["afterimage_turns"] -= 1
            if cur.get("stunned"):
                cur["stunned"] = False
                b["combat_log"].append(f"{cur['name']} is stunned and loses this turn!")
                b["turn_idx"] += 1
                continue
            if not cur.get("is_user_controlled"):
                self._execute_ai_turn(cur)
                self._apply_kaioken_strain(cur)
                if self._check_combat_end():
                    return
                b["turn_idx"] += 1
                continue
            inc = b["incoming_attacks"].get(cur["id"], [])
            if inc:
                if self.net_role == "host" and cur.get("owner_session_id") not in (None, "host", "local"):
                    if cur.get("afterimage_turns", 0) > 0:
                        atk = inc.pop(0)
                        cur["afterimage_turns"] = 0
                        attacker = next((x for x in b["combatants"] if x["id"] == atk.get("attacker_id")), None)
                        counter = max(1, int(self._compute_technique_damage(cur, "Punch") * .65))
                        if attacker and attacker["hp"] > 0: attacker["hp"] = max(0, attacker["hp"] - counter)
                        b["combat_log"].append(f"{cur['name']}'s afterimage evaded {atk.get('skill','attack')} and countered for {counter:,} damage!")
                        if inc:
                            self._request_remote_defense(cur, inc[0])
                        self._refresh_combat_window()
                        return
                    if not b.get("remote_defense_pending"):
                        self._request_remote_defense(cur, inc[0])
                    return
                self._resolve_incoming_defenses(cur)
                if self._check_combat_end(): return
                if cur["hp"] <= 0:
                    b["turn_idx"] += 1
                    continue
            return

        if not self._check_combat_end():
            for _cmb in b.get("combatants", []): _cmb["keen_sight_active"] = False
            b["round"] += 1
            self._begin_combat_round()

    def _technique_cooldown(self, skill_info, skill_name=""):
        """Scale cooldown by technique impact/cost, never exceeding five turns."""
        if skill_name.startswith("Solar Flare"):
            return 2
        kind = skill_info.get("kind", "utility")
        power = float(skill_info.get("power", 1.0))
        cost = int(skill_info.get("ki_cost", 0))
        if kind == "physical": return 0
        score = power + cost / 45.0
        if score >= 5.0: return 5
        if score >= 4.0: return 4
        if score >= 3.0: return 3
        if score >= 2.0: return 2
        return 1

    def _cooldown_left(self, combatant, skill_name):
        return int(combatant.get("cooldowns", {}).get(skill_name, 0))

    def _tick_combat_cooldowns(self, combatant):
        cds = combatant.setdefault("cooldowns", {})
        for name in list(cds):
            cds[name] = max(0, int(cds[name]) - 1)
            if cds[name] <= 0: cds.pop(name, None)

    def _compute_technique_damage(self, attacker, skill_name):
        sk = SKILLS_DB.get(skill_name, {"kind": "physical", "power": 1.1})
        m_val = attacker.get("mastery", {}).get(skill_name, 1)
        m_mult = 0.85 + (m_val / 100.0) * 0.45
        # Kaioken scales the combatant's live attributes (STR/KI/SPD/VIT). For
        # damage, reconstruct the pre-Kaioken offense and scale the final result
        # once, so the PL contribution is boosted too without double-stacking.
        kaioken_mult = max(1.0, float(attacker.get("kaioken_multiplier", 1.0)))
        offense_stat = attacker["str"] if sk["kind"] == "physical" else attacker["ki_stat"]
        if kaioken_mult > 1.0:
            offense_stat = offense_stat / kaioken_mult
        base_offense = offense_stat * 0.72 + (attacker.get("base_pl", attacker["pl"]) ** 0.64) * 1.85
        dmg = max(12, int(round(base_offense * sk.get("power", 1.1) * m_mult * attacker.get("combat_power_mult", 1.0) * kaioken_mult * (1.10 if attacker.get("race") == "Cerealian" and sk.get("kind") == "ki" else 1.0))))
        return dmg

    def _scaled_combat_cost(self, combatant, kind, base_cost):
        """Keep resource costs meaningful as maximum Ki/Stamina pools grow."""
        base_cost = max(0, int(base_cost))
        pool = max(100, int(combatant.get("max_ki" if kind == "ki" else "max_stam", 200)))
        if kind == "ki":
            # Ki attacks and other Ki-paid actions are intentionally more demanding.
            base_cost = int(math.ceil(base_cost * 2.50))
            return max(base_cost, int(math.ceil(pool * (0.045 + base_cost / 1050.0))))
        return max(base_cost, int(math.ceil(pool * (0.025 + base_cost / 1000.0))))

    def _defense_stamina_cost(self, defender, incoming_damage, fraction_avoided=1.0):
        """Price a defensive action against the actual amount of damage it prevents."""
        avoided = max(0, int(incoming_damage * fraction_avoided))
        max_hp = max(1, int(defender.get("max_hp", 1)))
        max_stam = max(1, int(defender.get("max_stam", 1)))
        impact_ratio = min(1.0, avoided / max_hp)
        return max(5, int(math.ceil(max_stam * (0.035 + impact_ratio * 0.42) * 0.65)))

    def _resolve_incoming_defenses(self, defender):
        b = self.active_battle
        if not b:
            return
        attacks = list(b["incoming_attacks"].get(defender["id"], []))
        b["incoming_attacks"][defender["id"]] = []

        for atk in attacks:
            if defender["hp"] <= 0:
                break
            attacker = next((x for x in b["combatants"] if x["id"] == atk["attacker_id"]), None)
            atk_name = atk["attacker_name"]
            sk_name = atk["skill"]
            raw_dmg = atk["damage"]
            hp_before_attack = defender.get("hp",0)
            if defender.get("char_ref"):
                defender["char_ref"]["hygiene"] = max(0.0,float(defender["char_ref"].get("hygiene",100))-0.15)

            if defender.get("afterimage_turns", 0) > 0:
                defender["afterimage_turns"] = 0
                counter_dmg = max(1, int(self._compute_technique_damage(defender, "Punch") * .65))
                if attacker and attacker["hp"] > 0: attacker["hp"] = max(0, attacker["hp"] - counter_dmg)
                b["combat_log"].append(f"{defender['name']}'s afterimage evaded {sk_name} and countered for {counter_dmg:,} damage!")
                continue
            choice = self._prompt_defense_choice(defender, atk_name, sk_name, raw_dmg)
            if choice == "absorb_ki" and defender.get("race") == "Android" and SKILLS_DB.get(sk_name, {}).get("kind") in ("ki", "stun"):
                absorb_cost = 35
                if defender["stam"] >= absorb_cost:
                    defender["stam"] -= absorb_cost
                    attack_info = SKILLS_DB.get(sk_name, {})
                    attack_cost = self._scaled_combat_cost(attacker, "ki", attack_info.get("ki_cost",0)) if attacker and attack_info.get("ki_cost",0) else 0
                    restored = int(math.ceil(attack_cost * 0.50))
                    defender["ki"] = min(defender["max_ki"], defender["ki"] + restored)
                    b["combat_log"].append(f"[KI ABSORPTION] {defender['name']} absorbed {sk_name}, nullifying the attack and restoring {restored:,} Ki (50% of its {attack_cost:,} Ki cost; -{absorb_cost} Stamina).")
                else:
                    applied = self._apply_combat_damage(defender, raw_dmg, sk_name)
                    b["combat_log"].append(f"[ABSORPTION FAILED] {defender['name']} needed 35 Stamina and took {applied:,} damage.")
            elif choice == "take_damage":
                applied = self._apply_combat_damage(defender, raw_dmg, sk_name)
                b["combat_log"].append(f"[TAKE DAMAGE] {defender['name']} took {applied:,} damage after armor from {atk_name}'s {sk_name}.")
            elif choice == "dodge":
                dodge_cost = self._defense_stamina_cost(defender, raw_dmg, 1.0)
                if defender["stam"] >= dodge_cost:
                    defender["stam"] -= dodge_cost
                    b["combat_log"].append(f"[DODGE] {defender['name']} spent {dodge_cost} Stamina and completely dodged {atk_name}'s {sk_name}!")
                else:
                    applied = self._apply_combat_damage(defender, raw_dmg, sk_name)
                    b["combat_log"].append(f"[DODGE FAILED] Not enough Stamina! {defender['name']} took {applied:,} damage from {sk_name}!")
            elif choice == "block":
                block_cost = self._defense_stamina_cost(defender, raw_dmg, 0.5)
                if defender["stam"] >= block_cost:
                    defender["stam"] -= block_cost
                    reduced = max(1, raw_dmg // 2)
                    applied = self._apply_combat_damage(defender, reduced, sk_name)
                    b["combat_log"].append(f"[BLOCK] {defender['name']} spent {block_cost} Stamina to guard; armor reduced the hit to {applied:,} damage!")
                else:
                    applied = self._apply_combat_damage(defender, raw_dmg, sk_name)
                    b["combat_log"].append(f"[BLOCK FAILED] Out of Stamina! {defender['name']} took {applied:,} damage!")
            elif choice == "counter":
                counter_sk = self._prompt_counter_technique(defender)
                if not counter_sk:
                    applied = self._apply_combat_damage(defender, raw_dmg, sk_name)
                    b["combat_log"].append(f"{defender['name']} hesitated and took {applied:,} damage from {sk_name}!")
                    if atk.get("bio_absorb") and attacker and defender.get("hp",0) < hp_before_attack and defender.get("hp",0) < defender.get("max_hp",1)*0.10: self._absorb_combatant_target(attacker,defender)
                    continue
                sk_info = SKILLS_DB[counter_sk]
                if sk_info["kind"] == "physical":
                    scost = self._scaled_combat_cost(defender, "stam", sk_info.get("stam_cost", 10))
                    if defender["stam"] < scost:
                        applied = self._apply_combat_damage(defender, raw_dmg, sk_name)
                        b["combat_log"].append(f"[COUNTER FAILED] Not enough Stamina for {counter_sk}! Took {applied:,} damage.")
                        if atk.get("bio_absorb") and attacker and defender.get("hp",0) < hp_before_attack and defender.get("hp",0) < defender.get("max_hp",1)*0.10: self._absorb_combatant_target(attacker,defender)
                        continue
                    defender["stam"] -= scost
                    defender["ki"] = min(defender["max_ki"], defender["ki"] + int(defender["max_ki"] * (sk_info.get("ki_regen",0) / 200.0)))
                else:
                    kcost = self._scaled_combat_cost(defender, "ki", sk_info.get("ki_cost", 15))
                    if defender["ki"] < kcost:
                        applied = self._apply_combat_damage(defender, raw_dmg, sk_name)
                        b["combat_log"].append(f"[COUNTER FAILED] Not enough Ki for {counter_sk}! Took {applied:,} damage.")
                        if atk.get("bio_absorb") and attacker and defender.get("hp",0) < hp_before_attack and defender.get("hp",0) < defender.get("max_hp",1)*0.10: self._absorb_combatant_target(attacker,defender)
                        continue
                    defender["ki"] -= kcost

                counter_dmg = self._compute_technique_damage(defender, counter_sk)
                combined_dmg = raw_dmg + counter_dmg

                secret_num = random.randint(1, 10)
                p_pick = simpledialog.askinteger(
                    "POWER STRUGGLE!",
                    f"{defender['name']} countered {atk_name}'s {sk_name} with {counter_sk}!\n"
                    f"Combined Clash Damage: {combined_dmg:,}\n\n"
                    f"Pick a number between 1 and 10 (closest to the secret number wins the clash):",
                    minvalue=1,
                    maxvalue=10,
                    parent=self.active_combat_win or self.root,
                )
                if p_pick is None:
                    p_pick = random.randint(1, 10)
                ai_pick = random.randint(1, 10)
                p_diff = abs(secret_num - p_pick)
                ai_diff = abs(secret_num - ai_pick)

                if p_diff <= ai_diff:
                    if attacker and attacker["hp"] > 0:
                        attacker["hp"] = max(0, attacker["hp"] - combined_dmg)
                    b["combat_log"].append(
                        f"[POWER STRUGGLE WON!] Secret: {secret_num} (You: {p_pick}, {atk_name}: {ai_pick}). "
                        f"{defender['name']} overwhelmed {atk_name} for {combined_dmg:,} combined damage!"
                    )
                else:
                    defender["hp"] = max(0, defender["hp"] - combined_dmg)
                    b["combat_log"].append(
                        f"[POWER STRUGGLE LOST!] Secret: {secret_num} (You: {p_pick}, {atk_name}: {ai_pick}). "
                        f"{atk_name} overpowered {defender['name']} for {combined_dmg:,} combined damage!"
                    )
            if atk.get("bio_absorb") and attacker and defender.get("hp",0) < hp_before_attack and defender.get("hp",0) < defender.get("max_hp",1)*0.10:
                self._absorb_combatant_target(attacker,defender)
            # Stamina is deducted as soon as each defense resolves, not batched until later attacks.
            if self.active_combat_win and self.active_combat_win.winfo_exists():
                try: self._refresh_combat_window()
                except Exception: pass

    def _choose_defense(self, choice):
        if choice == "absorb_ki":
            b = self.active_battle
            cur = self._get_current_turn_combatant() if b else None
            remote_pkt = getattr(self, "_remote_defense_pending", None) if self.net_role == "client" else None
            pending = remote_pkt.get("attack") if remote_pkt and remote_pkt.get("attack") else remote_pkt
            incoming = pending or (b.get("incoming_attacks", {}).get(cur["id"], [{}])[0] if b and cur and b.get("incoming_attacks", {}).get(cur["id"]) else {})
            if not cur or cur.get("race") != "Android" or SKILLS_DB.get(incoming.get("skill"), {}).get("kind") not in ("ki", "stun"):
                messagebox.showinfo("Ki Absorption Unavailable", "Absorb Ki is available only to Androids against incoming Ki attacks.")
                return
        if self.net_role == "client" and self._remote_defense_pending:
            pkt=self._remote_defense_pending
            response={"type":"defense_response","attack_id":pkt.get("attack_id"),"defender_id":pkt.get("defender_id"),"choice":choice}
            if choice == "counter":
                options=pkt.get("counter_options",[])
                if not options:
                    messagebox.showinfo("Counter Unavailable","You do not have enough Ki or Stamina to counter.")
                    response["choice"]="take_damage"
                else:
                    picked=simpledialog.askstring("Choose Counter Technique", "Available counters:\n"+"\n".join(options)+"\n\nEnter the exact technique name:", initialvalue=options[0], parent=self.active_combat_win)
                    if picked not in options:
                        response["choice"]="take_damage"
                    else:
                        power=simpledialog.askinteger("Power Struggle",f"You counter with {picked}. Pick a number from 1 to 10 for the power struggle:",minvalue=1,maxvalue=10,parent=self.active_combat_win)
                        if power is None: response["choice"]="take_damage"
                        else: response.update({"counter_skill":picked,"power_pick":power})
            self._net_send(self.net_sock,response)
            self._remote_defense_pending=None
            self._defense_pending=False
            self.defense_frame.pack_forget()
            return
        self.defense_choice_var.set(choice)

    def _prompt_defense_choice(self, defender, atk_name, sk_name, dmg):
        if not self.active_combat_win or not self.active_combat_win.winfo_exists():
            self.open_combat_window()
        if not self.active_combat_win or not self.active_combat_win.winfo_exists():
            return "block"
        self._defense_pending = True
        for btn in getattr(self, "combat_attack_buttons", []):
            try: btn.configure(state="disabled")
            except Exception: pass
        # Resolve the attacker from the active battle. This method previously
        # referenced an undefined local named `attacker`, raising NameError
        # before the Defense Actions panel could be displayed.
        battle = self.active_battle or {}
        attacker = next(
            (cmb for cmb in battle.get("combatants", [])
             if cmb.get("name") == atk_name),
            None,
        )
        keen_sight_multiplier = 2 if attacker and attacker.get("keen_sight_active") else 1
        dodge_cost = self._defense_stamina_cost(defender, dmg, 1.0) * keen_sight_multiplier
        block_cost = self._defense_stamina_cost(defender, dmg, 0.5) * keen_sight_multiplier
        absorb_available = defender.get("race") == "Android" and SKILLS_DB.get(sk_name, {}).get("kind") in ("ki", "stun")
        self.defense_prompt_lbl.config(text=f"{defender['name']} is under attack! {atk_name} used {sk_name} — {dmg:,} potential damage.")
        costs = {"dodge": dodge_cost, "block": block_cost, "absorb_ki": 35}
        labels = {"dodge": f"Dodge - {dodge_cost} Stamina", "block": f"Block - {block_cost} Stamina", "absorb_ki": "Absorb - 35 Stamina"}
        counter_usable = any(
            (SKILLS_DB.get(name, {}).get("kind") == "physical" and defender.get("stam", 0) >= self._scaled_combat_cost(defender, "stam", SKILLS_DB.get(name, {}).get("stam_cost", 10)))
            or (SKILLS_DB.get(name, {}).get("kind") == "ki" and defender.get("ki", 0) >= self._scaled_combat_cost(defender, "ki", SKILLS_DB.get(name, {}).get("ki_cost", 15)))
            for name in defender.get("skills", [])
        )
        for action, btn in getattr(self, "defense_action_buttons", {}).items():
            if action in costs:
                affordable = (defender.get("stam", 0) >= costs[action])
                if action == "absorb_ki": affordable = affordable and absorb_available
                btn.configure(text=labels[action], state="normal" if affordable else "disabled")
            elif action == "counter":
                btn.configure(state="normal" if counter_usable else "disabled")
            else:
                btn.configure(state="normal")
        self.defense_choice_var.set("")
        self.defense_frame.configure(text="INCOMING ATTACK — DEFEND NOW")
        self.defense_frame.pack(fill=tk.X, padx=10, pady=(2, 4), before=self.combatants_frame)
        self.active_combat_win.lift()
        self.active_combat_win.wait_variable(self.defense_choice_var)
        choice = self.defense_choice_var.get() or "take_damage"
        self.defense_prompt_lbl.config(text="No incoming attacks.")
        self.defense_frame.pack_forget()
        self._defense_pending = False
        return choice

    def _prompt_counter_technique(self, defender):
        usable = []
        for sk in defender["skills"]:
            info = SKILLS_DB.get(sk, {})
            if info.get("kind") in ("physical", "ki"):
                if info["kind"] == "physical" and defender["stam"] >= self._scaled_combat_cost(defender, "stam", info.get("stam_cost", 10)):
                    usable.append(sk)
                elif info["kind"] == "ki" and defender["ki"] >= self._scaled_combat_cost(defender, "ki", info.get("ki_cost", 15)):
                    usable.append(sk)
        if not usable:
            return None
        usable.sort()
        res = {"sk": usable[0]}
        dlg = tk.Toplevel(self.active_combat_win or self.root)
        dlg.title("Choose Counter Technique")
        dlg.configure(bg="#141b2b")
        dlg.transient(self.active_combat_win or self.root)
        dlg.grab_set()
        ttk.Label(dlg, text="Select a Technique for the Power Struggle:", padding=8, foreground="#38bdf8").pack()
        lb = tk.Listbox(dlg, height=10, width=42, bg="#101726", fg="#f8fafc", font=("Segoe UI", 9))
        lb.pack(padx=10, pady=4)
        for sk in usable:
            dmg = self._compute_technique_damage(defender, sk)
            lb.insert(tk.END, f"{sk} (Est. Dmg: {dmg:,})")
        lb.selection_set(0)

        def confirm():
            sel = lb.curselection()
            if sel:
                res["sk"] = usable[sel[0]]
            dlg.destroy()

        ttk.Button(dlg, text="Launch Counter!", style="Accent.TButton", command=confirm).pack(pady=8)
        self.root.wait_window(dlg)
        return res["sk"]

    def _execute_ai_turn(self, ai_cmb):
        b = self.active_battle
        if not b:
            return
        inc = list(b["incoming_attacks"].get(ai_cmb["id"], []))
        b["incoming_attacks"][ai_cmb["id"]] = []
        _opening_target=(ai_cmb.get("spec",{}) or {}).get("kill_target_on_first_turn")
        if _opening_target and not ai_cmb.get("scripted_opening_done"):
            ai_cmb["scripted_opening_done"] = True
            _victim=next((x for x in b.get("combatants",[]) if x.get("name")==_opening_target and x.get("hp",0)>0),None)
            if _victim:
                _victim["hp"]=0
                b["combat_log"].append(f"{ai_cmb['name']} turns on {_victim['name']} and destroys him in a single, effortless strike!")
        for atk in inc:
            if ai_cmb["hp"] <= 0: break
            attacker = next((x for x in b["combatants"] if x["id"] == atk.get("attacker_id")), None)
            if ai_cmb.get("afterimage_turns", 0) > 0:
                ai_cmb["afterimage_turns"] = 0
                if attacker and attacker["hp"] > 0:
                    counter = max(1, int(self._compute_technique_damage(ai_cmb, "Punch") * .65))
                    attacker["hp"] = max(0, attacker["hp"] - counter)
                b["combat_log"].append(f"{ai_cmb['name']}'s afterimage evaded {atk['skill']} and struck back!")
            elif ai_cmb.get("race") == "Android" and SKILLS_DB.get(atk.get("skill"),{}).get("kind") in ("ki","stun") and ai_cmb["stam"] >= 35 and random.random() < .55:
                ai_cmb["stam"] -= 35
                atk_info = SKILLS_DB.get(atk.get("skill"),{})
                atk_cost = self._scaled_combat_cost(attacker,"ki",atk_info.get("ki_cost",0)) if attacker and atk_info.get("ki_cost",0) else 0
                restored = int(math.ceil(atk_cost * .50))
                ai_cmb["ki"] = min(ai_cmb["max_ki"], ai_cmb["ki"] + restored)
                b["combat_log"].append(f"{ai_cmb['name']} absorbed {atk['skill']} (-35 Stamina, +{restored:,} Ki)!")
            elif ai_cmb["stam"] >= self._defense_stamina_cost(ai_cmb,atk["damage"],1.0) and (ai_cmb.get("evasion_turns", 0) > 0 or random.random() < .30):
                ai_cmb["stam"] -= self._defense_stamina_cost(ai_cmb,atk["damage"],1.0)
                b["combat_log"].append(f"{ai_cmb['name']} dodged {atk['attacker_name']}'s {atk['skill']}!")
            elif ai_cmb["stam"] >= self._defense_stamina_cost(ai_cmb,atk["damage"],0.5) and random.random() < .72:
                ai_cmb["stam"] -= self._defense_stamina_cost(ai_cmb,atk["damage"],0.5)
                red = max(1, atk["damage"] // 2)
                ai_cmb["hp"] = max(0, ai_cmb["hp"] - red)
                b["combat_log"].append(f"{ai_cmb['name']} blocked {atk['skill']} and took {red:,} damage.")
                if attacker and attacker["hp"] > 0 and random.random() < .16:
                    riposte = max(1, int(self._compute_technique_damage(ai_cmb, "Kick") * .5))
                    attacker["hp"] = max(0, attacker["hp"] - riposte)
                    b["combat_log"].append(f"{ai_cmb['name']} turned the block into a counter-kick for {riposte:,} damage!")
            else:
                ai_cmb["hp"] = max(0, ai_cmb["hp"] - atk["damage"])
                b["combat_log"].append(f"{ai_cmb['name']} failed to defend and took {atk['damage']:,} damage.")

        if ai_cmb["hp"] <= 0:
            return

        for _act in range(3):
            # NPCs can spend an action to rest when their Stamina is running low.
            _rest_cost = 20
            _rest_gain = max(1, int(ai_cmb.get("max_stam", 1) * 0.10))
            if (ai_cmb.get("fatigue", 0) >= _rest_cost
                    and ai_cmb.get("stam", 0) <= ai_cmb.get("max_stam", 1) * 0.35
                    and ai_cmb.get("stam", 0) < ai_cmb.get("max_stam", 1)):
                ai_cmb["fatigue"] = max(0, int(ai_cmb.get("fatigue", 0)) - _rest_cost)
                ai_cmb["stam"] = min(ai_cmb["max_stam"], ai_cmb["stam"] + _rest_gain)
                b["combat_log"].append(f"{ai_cmb['name']} takes a combat Rest (-20 Fatigue, +{_rest_gain:,} Stamina).")
                continue
            targets = [x for x in b["combatants"] if x["hp"] > 0 and x["side"] != ai_cmb["side"]]
            if not targets:
                break
            tgt = random.choice(targets)
            affordable = []
            for sk in ai_cmb["skills"]:
                inf = SKILLS_DB.get(sk, {})
                if inf.get("kind") == "physical" and ai_cmb["stam"] >= self._scaled_combat_cost(ai_cmb,"stam",inf.get("stam_cost", 6)):
                    affordable.append(sk)
                elif inf.get("kind") in ("ki","stun") and ai_cmb["ki"] >= self._scaled_combat_cost(ai_cmb,"ki",inf.get("ki_cost", 10)):
                    affordable.append(sk)
            if not affordable:
                stam_restore = max(1,int(ai_cmb["max_stam"]*0.06)); ki_restore = max(1,int(ai_cmb["max_ki"]*0.06))
                ai_cmb["stam"] = min(ai_cmb["max_stam"], ai_cmb["stam"] + stam_restore)
                ai_cmb["ki"] = min(ai_cmb["max_ki"], ai_cmb["ki"] + ki_restore)
                b["combat_log"].append(f"{ai_cmb['name']} gathered energy (+{ki_restore:,} Ki / +{stam_restore:,} Stamina).")
                continue
            sk_pick = random.choice(affordable)
            inf = SKILLS_DB[sk_pick]
            dmg = self._compute_technique_damage(ai_cmb, sk_pick)
            if inf["kind"] == "physical":
                ai_cmb["stam"] -= self._scaled_combat_cost(ai_cmb,"stam",inf.get("stam_cost", 8))
                ai_cmb["ki"] = min(ai_cmb["max_ki"], ai_cmb["ki"] + int(ai_cmb["max_ki"]*(inf.get("ki_regen",0)/200.0)))
            else:
                ai_cmb["ki"] -= self._scaled_combat_cost(ai_cmb,"ki",inf.get("ki_cost", 12))

            if tgt.get("is_user_controlled"):
                if tgt.get("afterimage_turns", 0) > 0:
                    tgt["afterimage_turns"] = 0
                    counter = max(1, int(self._compute_technique_damage(tgt, "Punch") * .65))
                    ai_cmb["hp"] = max(0, ai_cmb["hp"] - counter)
                    b["combat_log"].append(f"{tgt['name']}'s afterimage evaded {sk_pick} and countered {ai_cmb['name']} for {counter:,} damage!")
                else:
                    b["incoming_attacks"].setdefault(tgt["id"], []).append({
                        "attacker_id": ai_cmb["id"],
                        "attacker_name": ai_cmb["name"],
                        "skill": sk_pick,
                        "damage": dmg,
                    })
                    b["combat_log"].append(f"{ai_cmb['name']} aimed {sk_pick} (~{dmg:,} dmg) at {tgt['name']}!")
            else:
                applied = self._apply_combat_damage(tgt, dmg, sk_pick)
                b["combat_log"].append(f"{ai_cmb['name']} hit {tgt['name']} with {sk_pick} for {applied:,} damage!")

    def _armor_profile(self, combatant):
        ch = combatant.get("char_ref") if combatant else None
        if not ch:
            return 0, []
        equipped = ch.setdefault("equipped", {})
        durability = ch.setdefault("armor_durability", {})
        total_defense = 0
        pieces = []
        for slot in ARMOR_SLOTS:
            key = equipped.get("armor_" + slot)
            item = ITEMS_DB.get(key, {}) if key else {}
            if item.get("category") != "armor":
                continue
            current = int(durability.setdefault(key, item.get("durability", 100)))
            if current <= 0:
                continue
            total_defense += int(item.get("armor_defense", 0))
            pieces.append((key, item, current))
        return total_defense, pieces

    def _advance_injury_recovery(self, char):
        """Advance injuries by elapsed accelerated Earth-days; severe injuries take weeks or months."""
        if not char: return
        today = int(world_calendar(self.state, "Earth").get("earth_days", 0))
        last = int(char.get("injury_recovery_day", today))
        elapsed = max(0, min(30, today-last))
        if elapsed <= 0: return
        char["injury_recovery_day"] = today
        injury_map = char.setdefault("injury_map", {})
        for part, entries in list(injury_map.items()):
            for injury in list(entries):
                # Namekian physiology accelerates natural limb regeneration, but not instantly.
                reduction = elapsed * (3 if char.get("race") == "Namekian" and injury.get("type") == "Severed Limb" else 1)
                injury["days_remaining"] = max(0, int(injury.get("days_remaining", 1))-reduction)
                if injury["days_remaining"] <= 0: entries.remove(injury)
            if not entries: injury_map.pop(part, None)
        char["injuries"] = [f"{part}: {inj.get('type','Injury')}" for part, entries in injury_map.items() for inj in entries]

    def use_healing_chamber(self):
        if not self.can_act(): return
        if self.active_battle:
            messagebox.showinfo("Healing Chamber", "You cannot use a healing chamber during combat."); return
        c=self.char(); home=self._is_inside_owned_home(c)
        furniture=(home or {}).get("furniture", [])
        tier=0
        for item in furniture:
            item_text=str(item)
            match=re.search(r"(?:Healing Chamber(?: Tier)? |healing_chamber_t)(\d+)", item_text, re.I)
            if match: tier=max(tier,int(match.group(1)))
            elif "Healing Chamber" in item_text or "healing_chamber" in item_text.lower(): tier=max(tier,1)
        in_planet_facility=c.get("planet")=="Vegeta" and c.get("sub_area")=="Vegeta Healing Chamber"
        if not tier and not in_planet_facility:
            messagebox.showinfo("Healing Chamber", "You need to be inside a healing chamber facility or a home with an installed Healing Chamber."); return
        tier=max(tier,2 if in_planet_facility else 1)
        self.is_training=False; self.is_resting=True
        c["healing_chamber_until"]=time.time()+max(60, 900//tier)
        c["healing_chamber_tier"]=tier
        self.log(f"{c['name']} enters a Tier {tier} healing chamber. Recovery is accelerated while resting inside.")
        self.save_state(); self.push_client_state(); self.refresh_all()

    def use_medical_facility_treatment(self):
        """Purchase medical treatment at the Vegeta Royal District clinic."""
        if not self.can_act(): return
        c=self.char()
        if c.get("planet")!="Vegeta" or c.get("sub_area")!="Vegeta Healing Chamber":
            messagebox.showinfo("Medical Facility","Medical treatment is only available inside the Vegeta Healing Chamber.")
            return
        if self.active_battle:
            messagebox.showinfo("Medical Facility","Treatment cannot be administered during combat.")
            return
        options=[("Field Dressing",25000,3,0.35,"Treats minor wounds and restores 35% HP."),("Regenerative Therapy",100000,15,0.75,"Repairs serious injuries and restores 75% HP."),("Advanced Cellular Restoration",250000,60,1.0,"Provides extensive recovery and restores all HP, Ki, and Stamina.")]
        dlg=tk.Toplevel(self.root); dlg.title("Vegeta Royal Medical Facility"); dlg.transient(self.root); dlg.grab_set(); dlg.resizable(False,False)
        ttk.Label(dlg,text="SELECT MEDICAL TREATMENT",font=("Segoe UI",12,"bold"),padding=10).pack()
        ttk.Label(dlg,text=f"Available funds: {c.get('zeni',0):,} Zeni",padding=4).pack()
        def purchase(opt):
            name,cost,days,hp_frac,desc=opt
            if c.get("zeni",0)<cost:
                messagebox.showwarning("Insufficient Zeni",f"{name} costs {cost:,} Zeni.",parent=dlg); return
            c["zeni"]-=cost
            _injuries=c.setdefault("injury_map",{})
            for _part,_entries in list(_injuries.items()):
                for _inj in _entries:
                    _inj["days_remaining"]=max(0,int(_inj.get("days_remaining",1))-days)
                _injuries[_part]=[_inj for _inj in _entries if int(_inj.get("days_remaining",0))>0]
                if not _injuries[_part]: _injuries.pop(_part,None)
            c["injuries"]=[f"{_part}: {_inj.get('type','Injury')}" for _part,_entries in _injuries.items() for _inj in _entries]
            c["hp"]=min(get_max_hp(c),int(c.get("hp",0))+int(get_max_hp(c)*hp_frac))
            if name=="Advanced Cellular Restoration":
                c["ki_pool"]=get_max_ki(c); c["stamina_pool"]=get_max_stamina(c)
            self.log(f"{c['name']} received {name} at the Vegeta Royal Medical Facility (-{cost:,} Zeni; up to {days} recovery days).")
            dlg.destroy(); self.save_state(); self.push_client_state(); self.refresh_all()
        for _opt in options:
            _name,_cost,_days,_frac,_desc=_opt
            ttk.Button(dlg,text=f"{_name} — {_cost:,} Zeni\n{_desc}",command=lambda o=_opt:purchase(o),padding=7).pack(fill=tk.X,padx=10,pady=3)
        ttk.Button(dlg,text="Cancel",command=dlg.destroy).pack(pady=8)

    def _record_injury(self, char, damage, source="physical"):
        if not char or damage <= 0: return
        parts=["Head","Torso","Left Arm","Right Arm","Left Leg","Right Leg"]
        if char.get("race") in ("Saiyan", "Half-Saiyan"): parts.append("Tail")
        part=random.choice(parts)
        severity=min(1.0,damage/max(1,get_max_hp(char)))
        _source_kind=SKILLS_DB.get(source,{}).get("kind", "ki" if "ki" in str(source).lower() else "physical")
        if _source_kind == "ki" and severity > 0.72 and random.random() < 0.025:
            injury={"type":"Severed Limb","days_remaining":max(30,int(90+severity*180)),"severity":severity}
            if part in ("Head", "Torso"): part=random.choice(["Left Arm","Right Arm","Left Leg","Right Leg"])
        elif severity > 0.35 and random.random()<0.16:
            injury={"type":"Broken Bone","days_remaining":max(14,int(45+severity*90)),"severity":severity}
        else:
            injury={"type":random.choice(["Abrasion","Laceration","Bruise"]),"days_remaining":max(1,int(2+severity*8)),"severity":severity}
        char.setdefault("injury_map",{}).setdefault(part,[]).append(injury)
        char.setdefault("injuries",[]).append(f"{part}: {injury['type']}")
        self.log(f"{char.get('name','Fighter')} suffers a {injury['type'].lower()} to the {part.lower()}.")

    def _apply_combat_damage(self, defender, raw_damage, source="attack"):
        _battle=getattr(self,"active_battle",None)
        if defender.get("cell_exhibition_invulnerable") and _battle and int(_battle.get("round",1)) <= int(_battle.get("saga_script_state",{}).get("exhibition_until_round",0)):
            _battle["combat_log"].append("Perfect Cell remains completely unharmed by the attack!")
            return 0
        raw_damage = max(0, int(raw_damage))
        defense, pieces = self._armor_profile(defender)
        reduction = min(0.45, defense / (defense + 500.0)) if defense else 0.0
        final_damage = max(1, int(round(raw_damage * (1.0 - reduction)))) if raw_damage else 0
        ch = defender.get("char_ref") if defender else None
        if ch and pieces:
            durability = ch.setdefault("armor_durability", {})
            for key, item, current in pieces:
                wear = max(1, int(math.ceil(math.log10(raw_damage + 1) * 2.5)))
                left = max(0, current - wear)
                durability[key] = left
                if left <= 0:
                    slot = "armor_" + item.get("armor_slot", "torso")
                    if ch.setdefault("equipped", {}).get(slot) == key:
                        ch["equipped"][slot] = None
                    ch.setdefault("inventory", {})[key] = max(0, ch.setdefault("inventory", {}).get(key, 0) - 1)
                    if ch["inventory"].get(key, 0) <= 0:
                        ch["inventory"].pop(key, None)
                        durability.pop(key, None)
                    else:
                        # A stacked spare piece becomes the next full-durability instance.
                        durability[key] = item.get("durability", 100)
                    self.log(f"{ch.get('name','Fighter')}'s {item['name']} broke under the impact!")
                else:
                    self.log(f"{item['name']} absorbed part of the blow and lost {wear} durability ({left}/{item.get('durability',100)}).")
        defender["hp"] = max(0, int(defender.get("hp", 0)) - final_damage)
        # Android 20 flees once badly damaged; defeating Android 19 also forces his retreat.
        _spec = defender.get("spec", {}) or {}
        if _spec.get("escape_at_fraction") and defender["hp"] > 0 and defender["hp"] <= int(defender["max_hp"] * float(_spec["escape_at_fraction"])):
            defender["hp"] = 0
            if getattr(self, "active_battle", None): self.active_battle["combat_log"].append(f"{defender['name']} retreats, abandoning the fight!")
        if defender["hp"] <= 0 and defender.get("name", "").startswith("Android 19") and getattr(self, "active_battle", None):
            for _foe in self.active_battle.get("combatants", []):
                if _foe is not defender and _foe.get("name", "").startswith("Android 20") and _foe.get("hp", 0) > 0:
                    _foe["hp"] = 0
                    self.active_battle["combat_log"].append("With Android 19 defeated, Android 20 abandons the battle and escapes!")
        # Scripted saga bosses transform at half health and recover their phase-specific vitality.
        phases = defender.get("saga_phases") or []
        phase_idx = int(defender.get("saga_phase_index", 0))
        if phases and phase_idx < len(phases)-1 and defender["hp"] > 0 and defender["hp"] <= int(defender["max_hp"] * 0.50):
            next_phase = phases[phase_idx+1]
            old_name = defender["name"]
            defender["saga_phase_index"] = phase_idx+1
            defender["name"] = next_phase.get("name", old_name)
            defender["pl"] = int(next_phase.get("pl", defender.get("pl", 1)))
            defender["base_pl"] = defender["pl"]
            defender["spd"] = max(defender.get("spd",1), int(defender["pl"]*0.25))
            defender["str"] = max(defender.get("str",1), int(defender["pl"]*0.25))
            defender["ki_stat"] = max(defender.get("ki_stat",1), int(defender["pl"]*0.25))
            defender["vit"] = max(defender.get("vit",1), int(defender["pl"]*0.25))
            heal_fraction = float(next_phase.get("heal_fraction", 0.25))
            healed = int(defender["max_hp"] * heal_fraction)
            defender["hp"] = min(defender["max_hp"], defender["hp"] + healed)
            if b := getattr(self, "active_battle", None):
                b["combat_log"].append(f"{old_name} transforms into {defender['name']}! A surge of power restores {healed:,} HP!")
        # Cell Saga scripted absorption / Cell Games beats. These are encounter-state
        # transitions, not ordinary enemy drops or lethal player knockouts.
        b = getattr(self, "active_battle", None)
        if b and defender.get("spec", {}).get("script_role") in ("imperfect_cell", "semi_perfect_cell", "perfect_cell_exhibition"):
            _script=b.get("saga_stage_script")
            _state=b.setdefault("saga_script_state", {})
            _role=defender.get("spec", {}).get("script_role")
            _fraction=defender.get("hp",0)/max(1,defender.get("max_hp",1))
            if _script=="cell_android17_absorption" and _role=="imperfect_cell" and _fraction<=0.50 and not _state.get("android17_absorbed"):
                _android17=next((x for x in b.get("combatants",[]) if x.get("spec",{}).get("script_role")=="android17" and x.get("hp",0)>0),None)
                if _android17:
                    _android17["side"]="team_a"
                    b["combat_log"].append("Android 17 turns against Cell and briefly joins the fighters!")
                    _android17["hp"]=0
                    b["combat_log"].append("Cell seizes the opening and absorbs Android 17! His body convulses as his evolution begins.")
                defender["hp"]=0
                _state["android17_absorbed"]=True
                b["combat_log"].append("Imperfect Cell withdraws from the field. The next encounter begins with Semi-Perfect Cell.")
            elif _script=="cell_android18_absorption" and _role=="semi_perfect_cell" and _fraction<=0.50 and not _state.get("android18_absorbed"):
                _android18=self._make_combatant_from_enemy({"name":"Android 18","pl":155000000,"script_role":"android18"},idx=918,side="team_a")
                _android18["side"]="team_a"; _android18["hp"]=0
                b["combatants"].append(_android18)
                b["combat_log"].append("Android 18 joins the fighters, but Cell catches her before she can escape!")
                b["combat_log"].append("Cell absorbs Android 18 and achieves his perfect form!")
                defender["hp"]=0
                _state["android18_absorbed"]=True
            elif _script=="cell_games_exhibition" and _role=="perfect_cell_exhibition" and _fraction<=0.50 and not _state.get("cell_games_announced"):
                _state["cell_games_announced"]=True
                _state["exhibition_until_round"]=int(b.get("round",1))+1
                defender["hp"]=max(1,int(defender.get("max_hp",1)*0.50))
                defender["cell_exhibition_invulnerable"]=True
                b["combat_log"].append("Perfect Cell stops the fight. No attack can penetrate his guard as he demonstrates the gap in power.")
                b["combat_log"].append("Perfect Cell announces the Cell Games and invites the world's strongest fighters to challenge him.")
        ch_ref = defender.get("char_ref")
        if ch_ref and final_damage > 0 and random.random() < min(0.45, final_damage/max(1,defender.get("max_hp",1))*0.35):
            self._record_injury(ch_ref, final_damage, "ki" if "ki" in str(source).lower() else "physical")
        if ch_ref:
            equipped = ch_ref.setdefault("equipped", {})
            torso = equipped.get("armor_torso")
            torso_item = ITEMS_DB.get(torso, {}) if torso else {}
            torso_dur = ch_ref.setdefault("armor_durability", {}).get(torso, 0) if torso else 0
            torso_max = max(1, torso_item.get("durability",100)) if torso else 1
            protected = bool(torso and torso_dur / torso_max >= 0.30)
            if not protected:
                for under_slot in ("underwear", "bra"):
                    under_key = equipped.get(under_slot)
                    if under_key and under_key in ITEMS_DB:
                        dmap = ch_ref.setdefault("underwear_durability", {})
                        dmap.setdefault(under_key, 100)
                        wear = max(1, int(math.ceil(final_damage / max(1, defender.get("max_hp",1)) * 5)))
                        dmap[under_key] = max(0, dmap[under_key] - wear)
                        if dmap[under_key] <= 0:
                            equipped[under_slot] = None
                            self.log(f"{ch_ref['name']}'s {ITEMS_DB[under_key]['name']} was destroyed by the impact.")
        if defender.get("char_ref"):
            defender["char_ref"]["hygiene"] = max(0.0, float(defender["char_ref"].get("hygiene",100)) - min(2.0, final_damage / max(1, defender.get("max_hp",1)) * 2.0))
        return final_damage

    def _drop_carried_dragonballs(self, ch, planet, area):
        if not ch:
            return []
        dropped = []
        ground = self.state.setdefault("dropped_items", [])
        for db_set in ("earth", "namek"):
            for star in range(1, 8):
                key = f"{db_set}_db_{star}"
                qty = int(ch.setdefault("inventory", {}).get(key, 0))
                for _ in range(max(0, qty)):
                    ground.append({"id": uuid.uuid4().hex, "item_key": key, "planet": planet, "area": area, "sub_area": ch.get("sub_area"), "dropped_by": ch.get("name", "Unknown")})
                    dropped.append(ITEMS_DB[key]["name"])
                if qty > 0:
                    ch["inventory"][key] = 0
            ch["inventory"] = {k:v for k,v in ch["inventory"].items() if v > 0}
        if dropped:
            self.log(f"{ch.get('name','Fighter')} dropped carried Dragon Balls at {area} on {planet}: {', '.join(dropped)}.")
        return dropped

    def _afterlife_destination(self, ch):
        # At three or more active players, King Yemma routes souls by karma.
        active_players = len([sid for sid, meta in getattr(self, "net_players", {}).items() if meta.get("connected", True)])
        if active_players <= 0:
            active_players = 1
        if active_players < 3:
            return "Otherworld", "Check-In Station"
        alignment = str(ch.get("alignment", "Neutral")).strip().lower()
        if alignment in ("good", "heroic", "virtuous"):
            return "Otherworld", "Heaven"
        if alignment in ("evil", "villainous", "wicked"):
            return "Otherworld", "Hell"
        return "Otherworld", "King Kai's Planet"

    def _apply_attack_to_target(self, attacker, target, skill_name, damage):
        """Route incoming attacks through player defense or NPC defensive AI."""
        if target and target.get("is_player") and target.get("hp",0) - int(damage) < target.get("max_hp",1) * 0.10 and target.get("char_ref"):
            target["char_ref"]["zenkai_near_death_pending"] = True
        if target and target.get("race") == "Saiyan" and target.get("hp",0) - int(damage) < target.get("max_hp",1) * 0.25 and not target.get("warrior_pride_active"):
            target["warrior_pride_active"] = True
            for _st in ("str", "vit", "ki_stat", "spd"):
                target[_st] = max(1, int(round(target.get(_st,1) * 1.10)))
            if self.active_battle: self.active_battle["combat_log"].append(f"{target['name']} roars with Warrior Pride! All stats surge by 10%!")
        b = self.active_battle
        if not b or not target or target["hp"] <= 0: return
        if target.get("is_user_controlled") and target["id"] != attacker["id"]:
            if target.get("afterimage_turns", 0) > 0:
                target["afterimage_turns"] = 0
                counter_dmg = max(1, int(self._compute_technique_damage(target, "Punch") * .65))
                attacker["hp"] = max(0, attacker["hp"] - counter_dmg)
                b["combat_log"].append(f"{target['name']}'s afterimage evaded {skill_name} and countered for {counter_dmg:,} damage!")
                return "evaded"
            b.setdefault("incoming_attacks", {}).setdefault(target["id"], []).append({
                "attacker_id": attacker["id"], "attacker_name": attacker["name"],
                "skill": skill_name, "damage": damage, "bio_absorb": skill_name == "Absorb with Tail",
            })
            b["combat_log"].append(f"{attacker['name']} aimed {skill_name} (~{damage:,} damage) at {target['name']}! Choose a defense on their turn.")
            return "queued"
        if not target.get("is_user_controlled"):
            roll = random.random()
            if target.get("afterimage_turns", 0) > 0:
                target["afterimage_turns"] = 0
                avoided = True
                b["combat_log"].append(f"{target['name']} used an afterimage to evade {skill_name}!")
                return "evaded"
            elif target.get("evasion_turns", 0) > 0 and target["stam"] >= self._defense_stamina_cost(target, damage, 1.0) and roll < .68:
                target["stam"] -= self._defense_stamina_cost(target, damage, 1.0); avoided = True
                b["combat_log"].append(f"{target['name']} dodged {skill_name}!")
                return "evaded"
            elif target["stam"] >= self._defense_stamina_cost(target, damage, 0.5) and roll < .78:
                target["stam"] -= self._defense_stamina_cost(target, damage, 0.5); avoided = False
                reduced = max(1, damage // 2); target["hp"] = max(0, target["hp"] - reduced)
                b["combat_log"].append(f"{target['name']} blocked {skill_name}, reducing the hit to {reduced:,} damage.")
                if random.random() < .18 and attacker["hp"] > 0:
                    riposte = max(1, int(self._compute_technique_damage(target, "Kick") * .45))
                    attacker["hp"] = max(0, attacker["hp"] - riposte)
                    b["combat_log"].append(f"{target['name']} countered with a quick kick for {riposte:,} damage!")
                return "blocked"
            else:
                avoided = False
            if avoided:
                if random.random() < .22 and attacker["hp"] > 0:
                    riposte = max(1, int(self._compute_technique_damage(target, "Punch") * .55))
                    attacker["hp"] = max(0, attacker["hp"] - riposte)
                    b["combat_log"].append(f"{target['name']} slipped past the attack and countered for {riposte:,} damage!")
                return "evaded"
        applied = self._apply_combat_damage(target, damage, skill_name)
        b["combat_log"].append(f"{attacker['name']} hit {target['name']} with {skill_name} for {applied:,} damage!")
        if skill_name == "Destructo Disc (Kienzan)" and target.get("hp", 0) > 0 and random.random() < 0.25:
            ref = target.get("char_ref")
            injuries = (ref or target).setdefault("injuries", {})
            candidates = [limb for limb in ("left_arm", "right_arm", "left_leg", "right_leg", "tail") if (limb != "tail" or (ref or target).get("has_tail", False)) and not injuries.get(limb, False)]
            if candidates:
                severed = random.choice(candidates); injuries[severed] = True
                target.setdefault("severed_limbs", []).append(severed)
                b["combat_log"].append(f"Kienzan severs {target['name']}'s {severed.replace('_',' ')}!")
        return "hit"

    def _absorb_combatant_target(self, attacker, target):
        b = self.active_battle
        if not b:
            return False
        target["hp"] = 0
        target["absorbed"] = True
        if target.get("is_player") and target.get("char_ref"):
            victim = target["char_ref"]
            learned = list(victim.get("skills", []))
            attacker_ref = attacker.get("char_ref")
            if attacker_ref:
                for skill in learned:
                    if skill in SKILLS_DB:
                        if skill not in attacker_ref.setdefault("skills", []) and len(attacker_ref["skills"]) < 10:
                            attacker_ref["skills"].append(skill)
                            learned_mastery = max(1, int(victim.get("skill_mastery", {}).get(skill, 1)))
                            attacker_ref.setdefault("skill_mastery", {})[skill] = learned_mastery
                            attacker.setdefault("skills", []).append(skill)
                            attacker.setdefault("mastery", {})[skill] = learned_mastery
                        else:
                            new_mastery = min(100, int(attacker_ref["skill_mastery"].get(skill, 1)) + 10)
                            attacker_ref.setdefault("skill_mastery", {})[skill] = new_mastery
                            attacker.setdefault("mastery", {})[skill] = new_mastery
        else:
            learned = list(target.get("skills", []))
            attacker_ref = attacker.get("char_ref")
            if attacker_ref:
                for skill in learned:
                    if skill in SKILLS_DB:
                        if skill not in attacker_ref.setdefault("skills", []) and len(attacker_ref["skills"]) < 10:
                            attacker_ref["skills"].append(skill)
                            attacker_ref.setdefault("skill_mastery", {})[skill] = 1
                            attacker.setdefault("skills", []).append(skill)
                            attacker.setdefault("mastery", {})[skill] = 1
                        else:
                            new_mastery = min(100, int(attacker_ref["skill_mastery"].get(skill, 1)) + 10)
                            attacker_ref.setdefault("skill_mastery", {})[skill] = new_mastery
                            attacker.setdefault("mastery", {})[skill] = new_mastery
                # Preserve the original Bio-Android racial reward, but only after a successful combat absorption.
                target_pl = max(1, int(target.get("base_pl", target.get("pl", 100))))
                old_pl = max(1, compute_pl(attacker_ref, ignore_suppression=True))
                pl_gain = max(15, int(target_pl * 0.25))
                attacker_ref["absorbed_pl"] = int(attacker_ref.get("absorbed_pl",0)) + pl_gain
                new_pl = max(1, compute_pl(attacker_ref, ignore_suppression=True))
                ratio = new_pl / old_pl
                attacker["pl"] = max(1, int(attacker.get("pl",old_pl) * ratio))
                attacker["base_pl"] = max(1, int(attacker.get("base_pl",old_pl) * ratio))
                if target.get("name") in NPCS_DB:
                    _loc_key = f"{attacker_ref.get('planet')}:{attacker_ref.get('area')}:{target['name']}"
                    self.state.setdefault("dead_npcs",{})[_loc_key] = time.time() + NPC_RESPAWN_SECONDS
                b["combat_log"].append(f"Bio-Absorption! {attacker['name']} assimilated {target['name']} and gained +{pl_gain:,} permanent Power Level.")
        b["combat_log"].append(f"{attacker['name']} absorbed {target['name']} with their tail! Techniques were assimilated where available.")
        return True

    def _apply_kaioken_strain(self, combatant):
        if not combatant or float(combatant.get("kaioken_multiplier",1)) <= 1: return
        mult=float(combatant.get("kaioken_multiplier",1)); mastery=int((combatant.get("char_ref") or {}).get("kaioken_mastery",0))
        drain=max(1,int(combatant.get("max_hp",100)*(0.008*mult)*(1.0-mastery/125.0)))
        combatant["hp"]=max(0,int(combatant.get("hp",0))-drain)
        if combatant.get("char_ref") is not None: combatant["char_ref"]["hp"]=combatant["hp"]
        if self.active_battle: self.active_battle["combat_log"].append(f"Kaioken strain deals {drain:,} damage to {combatant.get('name','the fighter')}.")
        if combatant["hp"]<=0: combatant["kaioken_multiplier"]=1

    def open_kaioken_selector(self):
        c = self.char()
        if "Kaioken" not in c.get("skills", []):
            messagebox.showinfo("Kaioken", "King Kai must teach you the Kaioken technique first.")
            return
        if not self.active_battle:
            messagebox.showinfo("Kaioken", "Kaioken can only be activated during combat.")
            return
        cur = self._get_current_turn_combatant()
        if not cur or cur.get("char_ref") is not c:
            return
        pl = compute_pl(c, ignore_suppression=True)
        options = [(2,3000),(3,10000),(4,30000),(10,100000),(20,300000)]
        dlg = tk.Toplevel(self.root); dlg.title("Kaioken Multiplier"); dlg.transient(self.active_combat_win or self.root); dlg.configure(bg="#101726"); dlg.grab_set()
        ttk.Label(dlg,text="Choose a multiplier your body can sustain.",padding=12,justify=tk.CENTER).pack()
        for mult, req in options:
            ttk.Button(dlg,text=f"Kaioken x{mult}  —  {req:,} PL required",state="normal" if pl >= req else "disabled",command=lambda m=mult,r=req:(dlg.destroy(),self.activate_kaioken(m,r))).pack(fill=tk.X,padx=12,pady=3)

    def activate_kaioken(self, multiplier, required_pl):
        c=self.char(); cmb=self._get_current_turn_combatant()
        if not cmb or cmb.get("char_ref") is not c: return
        pl=compute_pl(c,ignore_suppression=True)
        if pl < required_pl:
            cmb["hp"]=0; c["hp"]=0; c["alive"]=False
            self.log(f"{c['name']} attempted Kaioken x{multiplier} at {pl:,} PL, below the {required_pl:,} PL threshold. Their body gave out instantly.")
            self.active_battle["combat_log"].append(f"{c['name']} is killed by the strain of attempting an unsustainable Kaioken multiplier.")
            if self._check_combat_end(): return
            self.active_battle["turn_idx"] += 1
            self._advance_to_next_valid_turn()
            self._refresh_combat_window()
            return
        # Apply Kaioken to this character's actual combatant attributes, not
        # merely to a detached damage modifier. Save the pre-Kaioken values so
        # damage can be scaled exactly once and Multi-Form can recombine safely.
        previous_mult = max(1.0, float(cmb.get("kaioken_multiplier", 1.0)))
        if previous_mult > 1.0:
            for stat_key in ("str", "spd", "ki_stat", "vit"):
                cmb[stat_key] = max(1, int(round(cmb.get(stat_key, 1) / previous_mult)))
        cmb["kaioken_base_stats"] = {k: cmb.get(k, 1) for k in ("str", "spd", "ki_stat", "vit")}
        cmb["kaioken_multiplier"] = float(multiplier)
        for stat_key in ("str", "spd", "ki_stat", "vit"):
            cmb[stat_key] = max(1, int(round(cmb["kaioken_base_stats"][stat_key] * float(multiplier))))

        # Recalculate the combat resource ceilings from the boosted attributes.
        # Preserve each resource's current percentage so Kaioken increases both
        # the displayed maximum and the current pool without granting a free refill.
        level = int((cmb.get("char_ref") or {}).get("level", 1))
        new_maxima = {
            "max_hp": max(120, int(cmb["vit"] * 6 + level * 35)),
            "max_ki": max(100, int(80 + cmb["ki_stat"] * 1.2 + level * 10)),
            "max_stam": max(100, int(80 + (cmb["vit"] + cmb["spd"]) * 0.6 + level * 10)),
        }
        for max_key, new_max in new_maxima.items():
            current_key = {"max_hp": "hp", "max_ki": "ki", "max_stam": "stam"}[max_key]
            old_max = max(1, int(cmb.get(max_key, new_max)))
            old_current = max(0, int(cmb.get(current_key, 0)))
            cmb[max_key] = new_max
            cmb[current_key] = min(new_max, int(round(old_current * new_max / old_max)))

        cmb["combat_power_mult"] = 1.0
        cmb.setdefault("status_effects",{})["Kaioken"]={"name":f"Kaioken x{multiplier}","description":f"STR, SPD, KI and VIT multiplied by {multiplier}x. Costs health at the end of each turn; higher mastery reduces the strain.","turns":-1,"multiplier":float(multiplier)}
        c["kaioken_multiplier"]=multiplier
        c["kaioken_mastery"]=min(100,int(c.get("kaioken_mastery",0))+1)
        self.log(f"{c['name']} activates Kaioken x{multiplier}! The crimson aura tears at their body.")
        self.active_battle["actions_left"] -= 1
        if self.active_battle["actions_left"] <= 0:
            self._apply_kaioken_strain(cmb)
            self.active_battle["turn_idx"] += 1
            self._advance_to_next_valid_turn()
        self._refresh_combat_window()

    def player_use_combat_skill(self, skill_name, target_id):
        if skill_name == "Kaioken":
            self.open_kaioken_selector()
            return
        b = self.active_battle
        if not b: return
        cur = self._get_current_turn_combatant()
        if self.net_role == "client":
            if cur and cur.get("owner_session_id") == self.net_session_id:
                self._net_send(self.net_sock,{"type":"battle_action","battle_id":b.get("battle_id"),"skill":skill_name,"target_id":target_id})
            return
        if self.net_role == "host" and cur and cur.get("owner_session_id") not in (None,"host","local") and getattr(self,"_remote_action_authorized_session",None) != cur.get("owner_session_id"):
            return
        if not cur or not cur.get("is_user_controlled") or b["actions_left"] <= 0: return
        if self._defense_pending or b.get("incoming_attacks", {}).get(cur["id"]):
            return
        if skill_name == "Use Senzu Bean":
            ch = cur.get("char_ref")
            inventory = ch.setdefault("inventory", {}) if ch else {}
            if not ch or int(inventory.get("senzu_bean", 0)) <= 0:
                b["combat_log"].append(f"{cur['name']} tried to use a Senzu Bean, but had none in their inventory.")
                self._refresh_combat_window()
                return
            inventory["senzu_bean"] = int(inventory.get("senzu_bean", 0)) - 1
            if inventory["senzu_bean"] <= 0:
                inventory.pop("senzu_bean", None)
            cur["hp"] = cur["max_hp"]
            cur["ki"] = cur["max_ki"]
            cur["stam"] = cur["max_stam"]
            ch["hp"] = get_max_hp(ch)
            ch["ki_pool"] = get_max_ki(ch)
            ch["stamina_pool"] = get_max_stamina(ch)
            ch["hunger"] = 100; ch["thirst"] = 100; ch["sleep"] = 100
            ch["injuries"] = []
            for _entries in ch.setdefault("injury_map", {}).values():
                _entries.clear()
            ch["injury_map"] = {}
            b["actions_left"] -= 1
            b["combat_log"].append(f"{cur['name']} used a Senzu Bean! HP, Ki, Stamina, Hunger, Thirst, Fatigue, and injuries fully restored. (-1 Senzu Bean)")
            self.save_state(); self.push_client_state()
            if b["actions_left"] <= 0:
                self._apply_kaioken_strain(cur)
                b["turn_idx"] += 1
                self._advance_to_next_valid_turn()
            self._refresh_combat_window()
            return
        if skill_name == "Rest":
            _fatigue = int(cur.get("fatigue", 0))
            _stamina = int(cur.get("stam", 0))
            _max_stamina = max(1, int(cur.get("max_stam", 1)))
            _fatigue_cost = 20
            _stamina_gain = max(1, int(_max_stamina * 0.10))
            if _fatigue < _fatigue_cost:
                b["combat_log"].append(f"{cur['name']} is too fatigued to Rest (requires 20 Fatigue).")
                self._refresh_combat_window()
                return
            if _stamina >= _max_stamina:
                b["combat_log"].append(f"{cur['name']} already has full Stamina and cannot benefit from Rest.")
                self._refresh_combat_window()
                return
            cur["fatigue"] = max(0, _fatigue - _fatigue_cost)
            cur["stam"] = min(_max_stamina, _stamina + _stamina_gain)
            if cur.get("char_ref"):
                # Persist combat Rest to the same field displayed as Fatigue in the main HUD.
                cur["char_ref"]["sleep"] = cur["fatigue"]
                cur["char_ref"]["stamina_pool"] = cur["stam"]
            b["actions_left"] -= 1
            b["combat_log"].append(f"{cur['name']} takes a combat Rest (-20 Fatigue, +{_stamina_gain:,} Stamina).")
            self.save_state(); self.push_client_state()
            if b["actions_left"] <= 0:
                self._apply_kaioken_strain(cur)
                b["turn_idx"] += 1
                self._advance_to_next_valid_turn()
            self._refresh_combat_window()
            return
        sk = SKILLS_DB.get(skill_name)
        if not sk or skill_name not in cur.get("skills",[]): return
        _race = cur.get("race")
        _racial_skill_races = {"Regenerate Limb": ("Namekian", "Bio-Android"), "Elastic Reform": ("Majin",), "Putty Absorption": ("Majin",), "Sacred Healing": ("Kai / Supreme Kai",), "Keen Sensory Sight": ("Cerealian",)}
        if skill_name in _racial_skill_races and _race not in _racial_skill_races[skill_name]: return
        cooldown = self._cooldown_left(cur, skill_name)
        if cooldown > 0:
            messagebox.showinfo("Technique Recharging", f"{skill_name} is on cooldown for {cooldown} more turn(s).")
            return
        kind = sk.get("kind", "utility")
        if kind == "physical" and cur.get("char_ref"):
            _injmap=cur["char_ref"].get("injury_map",{}) or {}
            _no_arms=all(any(_i.get("type")=="Severed Limb" for _i in _injmap.get(_part,[])) for _part in ("Left Arm","Right Arm"))
            _no_legs=all(any(_i.get("type")=="Severed Limb" for _i in _injmap.get(_part,[])) for _part in ("Left Leg","Right Leg"))
            if "punch" in skill_name.lower() and _no_arms:
                messagebox.showwarning("Unable to Attack", "Both arms have been severed. You cannot perform punching techniques until at least one arm is regenerated."); return
            if "kick" in skill_name.lower() and _no_legs:
                messagebox.showwarning("Unable to Attack", "Both legs have been severed. You cannot perform kicking techniques until at least one leg is regenerated."); return
        tgt = next((x for x in b["combatants"] if x["id"] == target_id and x["hp"] > 0), None)
        if (kind not in ("buff", "utility") or skill_name in ("Sense", "Putty Absorption", "Sacred Healing")) and not tgt:
            messagebox.showinfo("Select Target", "Select a living target first!")
            return
        if tgt and kind in ("physical", "ki", "stun") and tgt.get("side") == cur.get("side"):
            return
        if skill_name == "Sacred Healing" and tgt and tgt.get("side") != cur.get("side"):
            messagebox.showinfo("Ally Required", "Sacred Healing can only be used on yourself or an ally."); return
        if skill_name == "Putty Absorption" and tgt and tgt.get("side") == cur.get("side"):
            messagebox.showinfo("Enemy Required", "Putty Absorption must target an enemy."); return
        kcost = self._scaled_combat_cost(cur, "ki", sk.get("ki_cost", 0)) if sk.get("ki_cost", 0) else 0
        if cur["ki"] < kcost:
            messagebox.showwarning("Not Enough Ki", f"{skill_name} requires {kcost} Ki!")
            return
        scost = self._scaled_combat_cost(cur, "stam", sk.get("stam_cost", 0)) if sk.get("stam_cost", 0) else 0
        if kind == "physical" and cur["stam"] < scost:
            messagebox.showwarning("Not Enough Stamina", f"{skill_name} requires {scost} Stamina!")
            return
        dmg = self._compute_technique_damage(cur, skill_name)
        if cur.get("char_ref"):
            cur["char_ref"]["hygiene"] = max(0.0, float(cur["char_ref"].get("hygiene",100)) - 0.25)
        if kind == "physical":
            cur["stam"] -= scost
            regen = int(cur["max_ki"] * (sk.get("ki_regen", 0) / 200.0)) if sk.get("ki_regen", 0) else 0
            cur["ki"] = min(cur["max_ki"], cur["ki"] + regen)
            result = self._apply_attack_to_target(cur, tgt, skill_name, dmg)
            if skill_name == "Absorb" and result == "hit":
                restore = max(1, int(cur["max_ki"] * 0.05)); cur["ki"] = min(cur["max_ki"], cur["ki"] + restore)
                b["combat_log"].append(f"{cur['name']} drained {restore:,} Ki with Android Absorb!")
            if skill_name == "Absorb with Tail" and result == "hit" and tgt.get("hp", 0) < tgt.get("max_hp", 1) * 0.10:
                self._absorb_combatant_target(cur, tgt)
            b["combat_log"].append(f"{cur['name']} used {skill_name} (-{scost} Stam, +{regen} Ki).")
        elif kind == "ki":
            cur["ki"] -= kcost
            self._apply_attack_to_target(cur, tgt, skill_name, dmg)
            b["combat_log"].append(f"{cur['name']} unleashed {skill_name} (-{kcost} Ki).")
        elif kind == "stun":
            cur["ki"] -= kcost
            result = self._apply_attack_to_target(cur, tgt, skill_name, dmg)
            if result == "hit" and tgt.get("hp", 0) > 0:
                tgt["stunned"] = True
                b["combat_log"].append(f"{cur['name']} used {skill_name}; {tgt['name']} is stunned and will lose their next turn!")
        elif kind == "buff":
            cur["ki"] -= kcost
            if skill_name == "Power Up":
                mastery_now = int(cur.get("mastery", {}).get("Power Up", 1))
                boost = 1.0 + 0.10 * min(1.0, mastery_now / 100.0)
                active_power = cur.setdefault("status_effects", {}).get("Power Up")
                if active_power:
                    active_power["turns"] = 3
                    b["combat_log"].append(f"{cur['name']} refreshed their Power Up aura; its remaining duration is reset to three turns.")
                else:
                    for stat_key in ("str","spd","ki_stat","vit"):
                        cur[stat_key] = max(1, int(round(cur[stat_key] * boost)))
                    cur["pl"] = max(1, int(round(cur.get("pl",1) * boost)))
                    cur["base_pl"] = max(1, int(round(cur.get("base_pl",1) * boost)))
                    cur.setdefault("status_effects", {})["Power Up"] = {"name":"Power Up", "turns": 3, "multiplier":boost, "description":f"Raises STR, VIT, KI, and SPD by {(boost-1)*100:.1f}% for three turns. At 100 Mastery the boost reaches 10%."}
                    b["combat_log"].append(f"{cur['name']} powered up! STR, VIT, KI, and SPD rise by {(boost-1)*100:.1f}% for three turns.")
            else:
                cur["combat_power_mult"] = min(1.75, cur.get("combat_power_mult", 1.0) * 1.10)
                b["combat_log"].append(f"{cur['name']} activated {skill_name}; combat damage increased by 10%.")
        elif kind == "utility":
            cur["ki"] -= kcost
            if skill_name == "Keen Sensory Sight":
                if cur.get("keen_sight_used"):
                    messagebox.showinfo("Already Used", "Keen Sensory Sight can only be used once per combat."); cur["ki"] += kcost; return
                cur["keen_sight_used"] = True
                cur["keen_sight_active"] = True
                b["combat_log"].append(f"{cur['name']} activates Keen Sensory Sight! Opponents must spend twice the Stamina to dodge or block their attacks this round.")
            elif skill_name in ("Regenerate Limb", "Elastic Reform"):
                ch = cur.get("char_ref")
                if not ch: cur["ki"] += kcost; return
                injury_map = ch.setdefault("injury_map", {})
                severed = [(part, inj) for part, entries in injury_map.items() for inj in entries if inj.get("type") == "Severed Limb"]
                has_injuries = any(injury_map.values()) or bool(ch.get("injuries"))
                if not severed and (skill_name != "Elastic Reform" or not has_injuries):
                    messagebox.showinfo("Nothing to Regenerate", "There are no severed limbs or injuries to regenerate."); cur["ki"] += kcost; return
                restored_part = severed[0][0] if severed else "injuries"
                if skill_name == "Elastic Reform":
                    for entries in injury_map.values(): entries.clear()
                    ch["injuries"] = []
                    b["combat_log"].append(f"{cur['name']} reshapes their body with Elastic Reform, restoring {restored_part} and clearing all injuries!")
                else:
                    part, injury = severed[0]; injury_map[part].remove(injury)
                    b["combat_log"].append(f"{cur['name']} spends Ki to regenerate their {part}!")
            elif skill_name == "Putty Absorption":
                if not tgt or tgt.get("hp",0) >= tgt.get("max_hp",1) * 0.10:
                    messagebox.showinfo("Target Too Strong", "Putty Absorption can only be used on an enemy below 10% HP."); cur["ki"] += kcost; return
                self._absorb_combatant_target(cur, tgt)
                b["combat_log"].append(f"{cur['name']} hurls a glob of living putty and absorbs {tgt['name']}!")
            elif skill_name == "Sacred Healing":
                heal = max(1, int(tgt.get("max_hp",1) * 0.25))
                tgt["hp"] = min(tgt.get("max_hp",1), tgt.get("hp",0) + heal)
                b["combat_log"].append(f"{cur['name']} channels sacred light into {tgt['name']}, restoring {heal:,} HP.")
            elif skill_name == "Sense":
                target_pl = tgt["pl"] if tgt else cur["pl"]
                ratio = target_pl / max(1, cur["pl"])
                verdict = "far stronger" if ratio >= 1.5 else "stronger" if ratio > 1.08 else "roughly equal" if ratio >= .92 else "weaker" if ratio >= .67 else "far weaker"
                b["combat_log"].append(f"{cur['name']} used Sense on {tgt['name'] if tgt else 'the battlefield'}: target is {verdict} (estimated PL {target_pl:,}).")
            elif skill_name == "Suppress":
                cur["suppressed"] = True
                cur["pl"] = max(1, int(cur["pl"] * .25))
                b["combat_log"].append(f"{cur['name']} suppressed their ki signature; sensed Power Level drops to 25% until combat ends.")
            elif skill_name == "Multi-Form Technique":
                if not cur.get("multi_form_used") and not cur.get("multi_form_active"):
                    original = {k: cur.get(k) for k in ("str", "spd", "ki_stat", "vit", "pl", "base_pl", "max_hp", "max_ki", "max_stam", "hp", "ki", "stam", "kaioken_multiplier")}
                    cur["multi_form_original"] = original
                    for stat in ("str", "spd", "ki_stat", "vit", "pl", "base_pl"):
                        cur[stat] = max(1, int(cur[stat] / 3))
                    for pool_key in ("max_hp", "max_ki", "max_stam", "hp", "ki", "stam"):
                        if pool_key in cur: cur[pool_key] = max(1, int(cur[pool_key] / 3))
                    cur["multi_form_active"] = True
                    cur["multi_form_used"] = True
                    for clone_i in (1, 2):
                        clone = dict(cur)
                        clone.update({"id":f"clone:{b['battle_id']}:{cur['id']}:{clone_i}", "name":f"{cur['name']}'s Clone {clone_i}", "is_player":False, "is_user_controlled":False, "is_clone":True, "owner_session_id":None, "char_ref":None, "portrait_path":cur.get("portrait_path", ""), "max_hp":max(1,int(cur["max_hp"])), "max_ki":max(1,int(cur["max_ki"])), "max_stam":max(1,int(cur["max_stam"])), "hp":max(1,int(cur["hp"])), "ki":int(cur["ki"]), "stam":int(cur["stam"]), "clone_master_id":cur["id"], "status_effects":{k:dict(v) for k,v in cur.get("status_effects",{}).items()}})
                        b["combatants"].append(clone)
                    b["combat_log"].append(f"{cur['name']} divided into two combat clones! The original and each clone now possess one-third of the original attributes.")
                else:
                    b["combat_log"].append(f"{cur['name']} has already divided their form this battle.")
            elif skill_name == "Afterimage Strike":
                cur["afterimage_turns"] = max(cur.get("afterimage_turns", 0), 1)
                b["combat_log"].append(f"{cur['name']} left an afterimage; the next incoming attack will be evaded and countered.")
            else:
                restored = max(1, int(cur["max_stam"] * 0.06))
                cur["stam"] = min(cur["max_stam"], cur["stam"] + restored)
                b["combat_log"].append(f"{cur['name']} used {skill_name} and recovered +{restored:,} Stamina.")
        cd = self._technique_cooldown(sk, skill_name)
        if cd:
            cur.setdefault("cooldowns", {})[skill_name] = cd
            b["combat_log"].append(f"{skill_name} cooldown: {cd} turn(s).")
        if cur.get("char_ref"):
            new_mastery = self.advance_skill_mastery(cur["char_ref"], skill_name, True)
            cur.setdefault("mastery", {})[skill_name] = new_mastery
        b["actions_left"] -= 1
        if self._check_combat_end(): return
        if b["actions_left"] <= 0:
            self._apply_kaioken_strain(cur)
            b["turn_idx"] += 1
            self._advance_to_next_valid_turn()
        self._refresh_combat_window()

    def player_flee_combat(self):
        """Attempt to escape combat; success removes this fighter, failure still ends the turn."""
        b = self.active_battle
        if not b: return
        cur = self._get_current_turn_combatant()
        if self.net_role == "client":
            if cur and cur.get("owner_session_id") == self.net_session_id:
                self._net_send(self.net_sock, {"type":"battle_flee", "battle_id":b.get("battle_id")})
            return
        if self.net_role == "host" and cur and cur.get("owner_session_id") not in (None, "host", "local") and getattr(self, "_remote_action_authorized_session", None) != cur.get("owner_session_id"):
            return
        if not cur or not cur.get("is_user_controlled") or self._defense_pending or b.get("incoming_attacks", {}).get(cur["id"]):
            return
        enemies = [x for x in b.get("combatants", []) if x.get("hp", 0) > 0 and x.get("side") != cur.get("side")]
        strongest_speed = max((int(x.get("spd", 1)) for x in enemies), default=1)
        own_speed = int(cur.get("spd", 1))
        chance = max(15, min(85, 50 + int((own_speed - strongest_speed) / max(1, strongest_speed) * 35)))
        roll = random.randint(1, 100)
        self._apply_kaioken_strain(cur)
        if roll <= chance:
            b["combat_log"].append(f"[FLEE SUCCESS] {cur['name']} escaped combat! (Escape chance: {chance}%; roll: {roll}.)")
            escaped_id = cur["id"]
            escaped_char = cur.get("char_ref")
            if escaped_char:
                escaped_char["hp"] = max(1, int(cur.get("hp", 1)))
                escaped_char["ki_pool"] = max(0, int(cur.get("ki", 0)))
                escaped_char["stamina_pool"] = max(0, int(cur.get("stam", 0)))
            b["combatants"][:] = [x for x in b["combatants"] if x.get("id") != escaped_id]
            b["turn_order"] = [x for x in b.get("turn_order", []) if x != escaped_id]
            b.get("incoming_attacks", {}).pop(escaped_id, None)
            if self._check_combat_end():
                return
            if b.get("turn_idx", 0) >= len(b.get("turn_order", [])):
                b["round"] += 1
                self._begin_combat_round()
            else:
                self._advance_to_next_valid_turn()
        else:
            b["combat_log"].append(f"[FLEE FAILED] {cur['name']} failed to escape! (Escape chance: {chance}%; roll: {roll}.) Their turn ends.")
            b["actions_left"] = 0
            b["turn_idx"] += 1
            self._advance_to_next_valid_turn()
        self._refresh_combat_window()

    def player_end_combat_turn(self):
        b = self.active_battle
        if not b: return
        cur = self._get_current_turn_combatant()
        if self.net_role == "client":
            if cur and cur.get("owner_session_id") == self.net_session_id:
                self._net_send(self.net_sock,{"type":"battle_end_turn","battle_id":b.get("battle_id")})
            return
        if self.net_role == "host" and cur and cur.get("owner_session_id") not in (None,"host","local") and getattr(self,"_remote_action_authorized_session",None) != cur.get("owner_session_id"):
            return
        self._apply_kaioken_strain(cur)
        if cur and cur.get("is_user_controlled"):
            bonus_rec = b["actions_left"] * 8
            cur["stam"] = min(cur["max_stam"], cur["stam"] + bonus_rec)
            cur["ki"] = min(cur["max_ki"], cur["ki"] + bonus_rec)
            b["combat_log"].append(f"{cur['name']} ended turn early (+{bonus_rec} Ki & Stamina).")
            b["actions_left"] = 0
            b["turn_idx"] += 1
            self._advance_to_next_valid_turn()
            self._refresh_combat_window()

    def _sync_combatants_back_to_chars(self):
        b = self.active_battle
        if not b:
            return
        for cmb in b["combatants"]:
            ch = cmb.get("char_ref")
            if ch:
                ch["hp"] = max(1 if ch.get("alive", True) else 0, int(cmb["hp"]))
                ch["ki_pool"] = max(0, int(cmb["ki"]))
                ch["stamina_pool"] = max(0, int(cmb["stam"]))
                # Main HUD Fatigue is backed by the character's "sleep" field.
                ch["sleep"] = max(0, min(100, int(cmb.get("fatigue", ch.get("sleep", 100)))))

    def _check_combat_end(self):
        b = self.active_battle
        if not b: return True
        alive_sides = set(x["side"] for x in b["combatants"] if x["hp"] > 0)
        if len(alive_sides) > 1: return False

        initiator_sid = b.get("initiator_session_id", self.net_session_id)
        initiator_char_uid=b.get("initiator_character_uid")
        initiator_uid=b.get("initiator_player_uid")
        player_cmb = next((x for x in b["combatants"] if initiator_char_uid and x.get("character_uid")==initiator_char_uid and x.get("is_player")), None)
        if player_cmb is None:
            player_cmb = next((x for x in b["combatants"] if initiator_uid and x.get("player_uid")==initiator_uid and x.get("is_player")), None)
        if player_cmb is None:
            player_cmb = next((x for x in b["combatants"] if x.get("owner_session_id") == initiator_sid and x.get("is_player")), None)
        if player_cmb is None:
            player_cmb = next((x for x in b["combatants"] if x.get("is_player")), None)
        player_side = player_cmb.get("side") if player_cmb else "team_a"
        player_won = player_side in alive_sides
        player_team = [x for x in b["combatants"] if x.get("is_player") and x.get("side") == player_side]
        losing_players = [x for x in b["combatants"] if x.get("is_player") and x.get("side") != player_side]
        initiator_char = player_cmb.get("char_ref") if player_cmb else self.char()
        if initiator_char is None: initiator_char = self.char()

        self._sync_combatants_back_to_chars()
        # Resolve player knockouts on both sides, including cooperative party members.
        for cmb in b["combatants"]:
            if cmb.get("is_player") and cmb.get("hp", 0) <= 0 and cmb.get("char_ref"):
                ch = cmb["char_ref"]
                if b.get("lethal", True):
                    ch["alive"] = False
                    death_planet = ch.get("planet", b.get("planet"))
                    death_area = ch.get("area", b.get("area"))
                    ch["last_death_loc"] = (death_planet, death_area)
                    self._drop_carried_dragonballs(ch, death_planet, death_area)
                    dest_planet, dest_area = self._afterlife_destination(ch)
                    ch["planet"] = dest_planet
                    ch["area"] = dest_area
                    ch["sub_area"] = None
                    self.log(f"{ch['name']} was defeated. King Yemma directed the soul to {dest_area}.")
                else:
                    ch["hp"] = 1
                    cmb["hp"] = 1
            if cmb.get("is_player") and cmb.get("char_ref") and cmb["char_ref"].get("race") in ("Saiyan", "Half-Saiyan") and cmb["char_ref"].get("zenkai_near_death_pending") and int(cmb["char_ref"].get("zenkai_uses",0)) < 3 and cmb["char_ref"].get("alive", True):
                _ch = cmb["char_ref"]
                for _st in ("str","vit","ki","spd"):
                    _ch.setdefault("stats",{})[_st] = max(1, int(round(_ch["stats"].get(_st,25) * 1.10)))
                _ch["zenkai_uses"] = int(_ch.get("zenkai_uses",0)) + 1
                _ch["zenkai_near_death_pending"] = False
                self.log(f"ZENKAI! { _ch['name'] } survived a near-fatal battle and permanently increased all base stats by 10% ({_ch['zenkai_uses']}/3).")

        if player_won:
            defeated_enemies = [x for x in b["combatants"] if not x.get("is_player") and x["side"] != player_side and x["hp"] <= 0]
            total_zeni = 0
            total_xp = 0
            defeated_players = [x for x in b["combatants"] if x.get("is_player") and x.get("side") != player_side and x.get("hp",0) <= 0]
            for team_cmb in player_team:
                if team_cmb.get("char_ref"):
                    team_cmb["char_ref"]["player_kills"] = team_cmb["char_ref"].get("player_kills",0) + len(defeated_players)
            for de in defeated_enemies:
                spec = de.get("spec", {})
                nd = NPCS_DB.get(de["name"], {})
                total_zeni += spec.get("reward_zeni", nd.get("reward_zeni", 250))
                total_xp += spec.get("xp", nd.get("xp", 100))
                for cmb in player_team:
                    ch = cmb.get("char_ref")
                    if ch:
                        ch["npc_kills"] = ch.get("npc_kills", 0) + 1
                        if ch.get("race") == "Frieza's Race": ch["cold_tyranny_stacks"] = min(5, int(ch.get("cold_tyranny_stacks",0)) + 1)
                if spec.get("is_monster") or nd.get("is_monster"):
                    recipient = initiator_char
                    recipient.setdefault("inventory", {})["monster_meat"] = recipient["inventory"].get("monster_meat", 0) + 1
                # Armor progression is loot-only above tier 3; invasion troops occupy tiers 11-17.
                _is_monster = spec.get("is_monster", nd.get("is_monster", False))
                _is_invasion_troop = bool(spec.get("is_invasion_npc") or spec.get("is_invasion"))
                if not _is_monster and not spec.get("is_saga") and not spec.get("is_invasion") and not spec.get("is_invasion_boss") and random.random() < (0.34 if _is_invasion_troop else 0.24):
                    race_text = (str(spec.get("race", "")) + " " + de.get("name", "")).lower()
                    armor_set = "saiyan" if "saiyan" in race_text else ("yardrat" if "yardrat" in race_text else ("kai" if "kai" in race_text else ("capsule" if any(x in race_text for x in ("android", "tuffle", "frieza", "cooler", "frost", "invader")) else "gi")))
                    pl_value = max(10, int(de.get("base_pl", de.get("pl", 100))))
                    if _is_invasion_troop:
                        tier = max(11, min(17, 11 + int(max(0, math.log10(pl_value)-6.0)*1.7)))
                    else:
                        tier = max(4, min(10, int(math.log10(pl_value)*1.5)))
                    candidates = [k for k in ARMOR_ITEM_KEYS[armor_set] if ITEMS_DB[k]["armor_tier"] == tier]
                    if candidates:
                        armor_drop = random.choice(candidates)
                        recipient = initiator_char
                        recipient.setdefault("inventory", {})[armor_drop] = recipient["inventory"].get(armor_drop, 0) + 1
                        recipient.setdefault("armor_durability", {}).setdefault(armor_drop, ITEMS_DB[armor_drop]["durability"])
                        self.log(f"ARMOR DROP! {recipient['name']} recovered {ITEMS_DB[armor_drop]['name']} (Tier {tier}).")
                if spec.get("is_invasion"):
                    drop_k = spec.get("drop_item")
                    if drop_k and drop_k in ITEMS_DB:
                        recipient = initiator_char
                        recipient.setdefault("inventory", {})[drop_k] = recipient["inventory"].get(drop_k, 0) + 1
                        self.log(f"INVASION BOSS DROP! Obtained {ITEMS_DB[drop_k]['name']}!")
                    _inv = self.state.get("invasion_boss")
                    if _inv:
                        self._clear_invasion_troops(_inv)
                        _armor_reward = _inv.get("armor_drop_item")
                        if _armor_reward in ITEMS_DB:
                            recipient = initiator_char
                            recipient.setdefault("inventory", {})[_armor_reward] = recipient["inventory"].get(_armor_reward, 0) + 1
                            recipient.setdefault("armor_durability", {}).setdefault(_armor_reward, ITEMS_DB[_armor_reward]["durability"])
                            self.log(f"INVASION BOSS ARMOR REWARD! Obtained {ITEMS_DB[_armor_reward]['name']} (Tier {ITEMS_DB[_armor_reward]['armor_tier']}).")
                    self.state["invasion_boss"] = None
                if not spec.get("is_saga") and not spec.get("is_invasion"):
                    self.state["dead_npcs"][f"{b['planet']}:{b['area']}:{de['name']}"] = time.time() + NPC_RESPAWN_SECONDS

            recipients = [x.get("char_ref") for x in player_team if x.get("char_ref")]
            if not recipients: recipients = [initiator_char]
            zeni_each = total_zeni // len(recipients)
            xp_each = total_xp // len(recipients)
            for ch in recipients:
                ch["zeni"] = ch.get("zeni", 0) + zeni_each
                self.grant_xp(ch, xp_each)
            self.log(f"VICTORY! {b['title']} won! Party rewards: +{total_zeni:,} Zeni and +{total_xp:,} XP shared among {len(recipients)} fighter(s).")
            cb = b.get("on_victory_cb")
            for _cmb in b.get("combatants", []):
                _ch = _cmb.get("char_ref")
                if _ch and _ch.get("race") in ("Namekian", "Bio-Android", "Majin"):
                    _imap = _ch.setdefault("injury_map", {})
                    for _part, _entries in _imap.items(): _entries[:] = [x for x in _entries if x.get("type") != "Severed Limb"]
                    if _ch.get("race") == "Majin":
                        for _entries in _imap.values(): _entries.clear()
                        _ch["injuries"] = []
            self.active_battle = None
            if self.active_combat_win:
                try: self.active_combat_win.destroy()
                except Exception: pass
                self.active_combat_win = None
            if callable(cb): cb()
        else:
            self.log(f"DEFEAT! {b['title']} was lost. The opposing side prevailed.")
            for _cmb in b.get("combatants", []):
                _ch = _cmb.get("char_ref")
                if _ch and _ch.get("race") in ("Namekian", "Bio-Android", "Majin"):
                    _imap = _ch.setdefault("injury_map", {})
                    for _part, _entries in _imap.items(): _entries[:] = [x for x in _entries if x.get("type") != "Severed Limb"]
                    if _ch.get("race") == "Majin":
                        for _entries in _imap.values(): _entries.clear()
                        _ch["injuries"] = []
            self.active_battle = None
            if self.active_combat_win:
                try: self.active_combat_win.destroy()
                except Exception: pass
                self.active_combat_win = None

        self.save_state()
        self.push_client_state()
        self.refresh_all()
        if self.net_role == "host": self.broadcast_state_to_clients()
        return True

    def open_combat_window(self):
        if not self.active_battle:
            return
        if self.active_combat_win and self.active_combat_win.winfo_exists():
            self.active_combat_win.lift()
            self._refresh_combat_window()
            return

        win = tk.Toplevel(self.root)
        win.title("Round-Based Combat Arena")
        win.geometry("1280x900")
        win.minsize(1100, 760)
        win.configure(bg="#0c101a")
        self.active_combat_win = win

        self.combat_hdr_lbl = ttk.Label(win, text="", font=("Segoe UI", 11, "bold"), foreground="#fbbf24", padding=8)
        self.combat_hdr_lbl.pack(fill=tk.X)

        self.combatants_frame = ttk.LabelFrame(win, text="Combatants (Portraits, HP, Ki, Stamina & Fatigue) — scroll horizontally for large battles", padding=6)
        self.combatants_frame.pack(fill=tk.X, padx=10, pady=4)
        self.combatants_canvas = tk.Canvas(self.combatants_frame, height=310, bg="#0c101a", highlightthickness=0)
        self.combatants_canvas.pack(fill=tk.X, expand=True)
        self.combatants_scrollbar = ttk.Scrollbar(self.combatants_frame, orient=tk.HORIZONTAL, command=self.combatants_canvas.xview)
        self.combatants_scrollbar.pack(fill=tk.X)
        self.combatants_canvas.configure(xscrollcommand=self.combatants_scrollbar.set)
        self.combatants_inner = ttk.Frame(self.combatants_canvas)
        self.combatants_canvas_window = self.combatants_canvas.create_window((0,0), window=self.combatants_inner, anchor="nw")
        self.combatants_inner.bind("<Configure>", lambda _e: self.combatants_canvas.configure(scrollregion=self.combatants_canvas.bbox("all")))
        self.combat_portrait_refs = []
        self.defense_frame = ttk.LabelFrame(win, text="DEFEND — Choose your response to the incoming attack", padding=8)
        # Hidden until this combatant is actually being attacked.
        self.defense_frame.pack_forget()
        self.defense_prompt_lbl = ttk.Label(self.defense_frame, text="No incoming attacks.", foreground="#fbbf24")
        self.defense_prompt_lbl.pack(anchor=tk.W)
        self.defense_choice_var = tk.StringVar(value="")
        defense_buttons = ttk.Frame(self.defense_frame)
        defense_buttons.pack(fill=tk.X, pady=(4, 0))
        _def_options = [("Dodge","dodge"),("Block","block"),("Counter","counter"),("Take Damage","take_damage")]
        if self.char().get("race") == "Android": _def_options.insert(2,("Absorb","absorb_ki"))
        self.defense_action_buttons = {}
        for label, value in _def_options:
            _btn = ttk.Button(defense_buttons, text=label, command=lambda v=value: self._choose_defense(v))
            _btn.pack(side=tk.LEFT, padx=4)
            self.defense_action_buttons[value] = _btn

        tgt_row = ttk.Frame(win, padding=(10, 4))
        tgt_row.pack(fill=tk.X)
        ttk.Label(tgt_row, text="Target Opponent:", font=("Segoe UI", 9, "bold"), foreground="#f87171").pack(side=tk.LEFT)
        self.combat_target_cb = ttk.Combobox(tgt_row, state="readonly", width=34)
        self.combat_target_cb.pack(side=tk.LEFT, padx=6)
        self.combat_senzu_btn = ttk.Button(tgt_row, text="Use Senzu Bean (0)", command=lambda: self.player_use_combat_skill("Use Senzu Bean", ""))
        self.combat_senzu_btn.pack(side=tk.RIGHT, padx=4)
        self.combat_rest_btn = ttk.Button(tgt_row, text="Rest (-20 Fatigue / +10% Stam)", command=lambda: self.player_use_combat_skill("Rest", ""))
        self.combat_rest_btn.pack(side=tk.RIGHT, padx=4)
        self.combat_scouter_btn = ttk.Button(tgt_row, text="Use Scouter", command=self.player_combat_scouter)
        self.combat_scouter_btn.pack(side=tk.RIGHT, padx=4)
        self.combat_flee_btn = ttk.Button(tgt_row, text="Flee", command=self.player_flee_combat); self.combat_flee_btn.pack(side=tk.RIGHT, padx=4)
        self.combat_end_early_btn = ttk.Button(tgt_row, text="End Turn Early", command=self.player_end_combat_turn); self.combat_end_early_btn.pack(side=tk.RIGHT, padx=4)

        tech_pane = ttk.PanedWindow(win, orient=tk.HORIZONTAL)
        tech_pane.pack(fill=tk.BOTH, expand=True, padx=10, pady=4)

        self.phys_frame = ttk.LabelFrame(tech_pane, text="Physical Attacks (Costs Stamina | Restores Ki)", padding=6)
        tech_pane.add(self.phys_frame, weight=1)

        self.ki_frame = ttk.LabelFrame(tech_pane, text="Ki & Special Techniques (Costs Ki)", padding=6)
        tech_pane.add(self.ki_frame, weight=1)

        clog_frame = ttk.LabelFrame(win, text="Combat Round Log", padding=6)
        clog_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(2, 8))
        self.combat_log_txt = tk.Text(clog_frame, height=8, wrap=tk.WORD, state=tk.DISABLED, bg="#090d16", fg="#e2e8f0", font=("Consolas", 9))
        self.combat_log_txt.pack(fill=tk.BOTH, expand=True)

        self._refresh_combat_window()

    def player_combat_scouter(self):
        b = self.active_battle
        cur = self._get_current_turn_combatant()
        if not b or not cur or self._defense_pending or b.get("incoming_attacks", {}).get(cur.get("id")):
            return
        ch = cur.get("char_ref")
        equipped = (ch or {}).get("equipped", {})
        scouter = next((v for k,v in equipped.items() if v and ("scouter" in str(k).lower() or ITEMS_DB.get(v,{}).get("category")=="scouter")), None)
        if not scouter:
            return
        targets = [x for x in b.get("combatants",[]) if x.get("hp",0)>0 and x.get("side") != cur.get("side")]
        if not targets: return
        lines = [f"{x['name']}: PL {int(x.get('pl',0)):,} | HP {int(x.get('hp',0)):,}/{int(x.get('max_hp',1)):,}" for x in targets]
        b.setdefault("combat_log",[]).append(f"{cur['name']} scanned the opposing team with their scouter.")
        messagebox.showinfo("Scouter Scan", "\n".join(lines), parent=self.active_combat_win)
        b["actions_left"] = max(0, int(b.get("actions_left",1))-1)
        if b["actions_left"] <= 0:
            b["turn_idx"] += 1; self._advance_to_next_valid_turn()
        self._refresh_combat_window()

    def _refresh_combat_window(self):
        b = self.active_battle
        win = self.active_combat_win
        if not b or not win or not win.winfo_exists():
            return

        # Dead Multi-Form clones disappear immediately rather than lingering as defeated combatants.
        dead_clone_ids = [x["id"] for x in b["combatants"] if x.get("is_clone") and x.get("hp",0) <= 0]
        if dead_clone_ids:
            _current_id = b.get("turn_order",[])[b.get("turn_idx",0)] if b.get("turn_idx",0) < len(b.get("turn_order",[])) else None
            b["combatants"][:] = [x for x in b["combatants"] if x["id"] not in dead_clone_ids]
            b["turn_order"] = [x for x in b.get("turn_order",[]) if x not in dead_clone_ids]
            if _current_id in b["turn_order"]: b["turn_idx"] = b["turn_order"].index(_current_id)
            for clone_id in dead_clone_ids: b.get("incoming_attacks",{}).pop(clone_id,None)
            for _master in b.get("combatants", []):
                if _master.get("multi_form_active") and not any(x.get("is_clone") and x.get("clone_master_id") == _master.get("id") and x.get("hp",0)>0 for x in b.get("combatants", [])):
                    original = _master.pop("multi_form_original", {})
                    _live_kaioken = max(1.0, float(_master.get("kaioken_multiplier", 1.0)))
                    _saved_kaioken = max(1.0, float(original.get("kaioken_multiplier", 1.0)))
                    for _k, _v in original.items():
                        if _v is not None: _master[_k] = _v
                    _master["kaioken_multiplier"] = _live_kaioken
                    _kaioken_restore = _live_kaioken / _saved_kaioken
                    if _kaioken_restore > 1.0:
                        for _stat_key in ("str", "spd", "ki_stat", "vit"):
                            _master[_stat_key] = max(1, int(round(_master.get(_stat_key, 1) * _kaioken_restore)))
                    _master["multi_form_active"] = False
                    b.setdefault("combat_log", []).append(f"{_master['name']} recombined after both clones were defeated; original stats restored.")
        cur = self._get_current_turn_combatant()
        cur_name = cur["name"] if cur else "None"
        self.combat_hdr_lbl.config(
            text=f"ROUND {b['round']} | Active Turn: {cur_name} | Actions Remaining: {b['actions_left']}/3 | {b['title']}"
        )

        for child in self.combatants_inner.winfo_children():
            child.destroy()
        self.combat_portrait_refs = []

        for cmb in b["combatants"]:
            card = ttk.Frame(self.combatants_inner, style="Card.TFrame", padding=6)
            card.pack(side=tk.LEFT, fill=tk.Y, expand=True, padx=4)

            cvs = tk.Canvas(card, width=64, height=64, bg="#090d16", highlightthickness=1, highlightbackground="#38bdf8" if cmb["side"] == "team_a" else "#ef4444")
            cvs.pack()
            p_path = cmb.get("portrait_path") or ""
            loaded = False
            if p_path and os.path.exists(p_path) and HAS_PIL:
                try:
                    im = Image.open(p_path).resize((60, 60))
                    tk_im = ImageTk.PhotoImage(im)
                    self.combat_portrait_refs.append(tk_im)
                    cvs.create_image(32, 32, image=tk_im)
                    loaded = True
                except Exception:
                    loaded = False
            if not loaded:
                init = "".join(w[0].upper() for w in cmb["name"].split()[:2]) or "DB"
                cvs.create_text(32, 32, text=init, fill="#fbbf24", font=("Segoe UI", 14, "bold"))

            status_tag = " [KO]" if cmb["hp"] <= 0 else (" [TURN]" if cur and cur["id"] == cmb["id"] else "")
            ttk.Label(card, text=f"{cmb['name']}{status_tag}", style="Card.TLabel", font=("Segoe UI", 9, "bold"), foreground="#38bdf8" if cmb["side"] == "team_a" else "#f87171").pack()

            ttk.Label(card, text=f"HP: {cmb['hp']}/{cmb['max_hp']}", style="Card.TLabel", font=("Consolas", 8), foreground="#34d399").pack(anchor=tk.W)
            hp_b = ttk.Progressbar(card, length=140, maximum=max(1, cmb["max_hp"]), value=cmb["hp"])
            hp_b.pack(pady=(0, 2))

            ttk.Label(card, text=f"Ki: {cmb['ki']}/{cmb['max_ki']}", style="Card.TLabel", font=("Consolas", 8), foreground="#38bdf8").pack(anchor=tk.W)
            ki_b = ttk.Progressbar(card, length=140, maximum=max(1, cmb["max_ki"]), value=cmb["ki"])
            ki_b.pack(pady=(0, 2))

            ttk.Label(card, text=f"Stam: {cmb['stam']}/{cmb['max_stam']}", style="Card.TLabel", font=("Consolas", 8), foreground="#facc15").pack(anchor=tk.W)
            st_b = ttk.Progressbar(card, length=140, maximum=max(1, cmb["max_stam"]), value=cmb["stam"])
            st_b.pack(pady=(0, 3))
            ttk.Label(card, text=f"Fatigue: {int(cmb.get('fatigue', 0))}/100", style="Card.TLabel", font=("Consolas", 8), foreground="#a78bfa").pack(anchor=tk.W)
            fatigue_b = ttk.Progressbar(card, length=140, maximum=100, value=max(0, min(100, int(cmb.get("fatigue", 0)))))
            fatigue_b.pack(pady=(0, 3))


            effects = cmb.get("status_effects", {}) or {}
            if cmb.get("stunned"):
                effects = dict(effects); effects["Stunned"] = {"name":"Stunned", "description":"The fighter is stunned and will lose their next turn."}
            if cmb.get("multi_form_active"):
                effects = dict(effects); effects["Multi-Form"] = {"name":"Multi-Form", "description":"The original fighter and two clones each have one-third of the original attributes and combat pools."}
            if cmb.get("afterimage_turns", 0):
                effects = dict(effects); effects["Afterimage"] = {"name":"Afterimage", "description":"The next incoming attack is evaded; the fighter may counterattack."}
            effect_row = ttk.Frame(card)
            effect_row.pack(fill=tk.X, pady=(2, 0))
            if not effects:
                ttk.Label(effect_row, text="No active effects", style="Card.TLabel", foreground="#64748b", font=("Segoe UI", 7)).pack(anchor=tk.W)
            for effect_name, effect in effects.items():
                icon = {"Power Up":"✦", "Stunned":"✕", "Multi-Form":"Ⅱ", "Afterimage":"◈"}.get(effect_name, "◆")
                color = "#fbbf24" if effect_name in ("Power Up", "Afterimage") else "#f87171" if effect_name == "Stunned" else "#a78bfa"
                _turns = effect.get("turns", effect.get("duration", None))
                _chip_text = f"{icon}\n{_turns}" if _turns is not None and int(_turns) >= 0 else icon
                chip = tk.Label(effect_row, text=_chip_text, bg="#1e293b", fg=color, padx=5, pady=1, font=("Segoe UI Symbol", 8, "bold"), relief="ridge", bd=1)
                chip.pack(side=tk.LEFT, padx=(0, 3))
                ToolTip(chip, f"{effect.get('name', effect_name)}\n{effect.get('description', 'Active combat effect.')}")

        self.combatants_canvas.configure(scrollregion=self.combatants_canvas.bbox("all"))
        my_side = cur["side"] if cur else "team_a"
        living_targets = [x for x in b["combatants"] if x["hp"] > 0 and x["side"] != my_side]
        target_label_to_id = {f"{x['name']}  ·  {x['id']}": x['id'] for x in living_targets}
        t_labels = list(target_label_to_id.keys())
        self.combat_target_cb["values"] = t_labels
        if t_labels and self.combat_target_cb.get() not in t_labels:
            self.combat_target_cb.set(t_labels[0])

        def get_selected_target_id():
            return target_label_to_id.get(self.combat_target_cb.get(), living_targets[0]["id"] if living_targets else "")

        for w in self.phys_frame.winfo_children():
            w.destroy()
        for w in self.ki_frame.winfo_children():
            w.destroy()
        self.combat_attack_buttons = []
        owns_turn = bool(cur and (cur.get("owner_session_id") == self.net_session_id if self.net_role in ("host", "client") else cur.get("owner_session_id") in (None, "local", "host")))
        can_attack_now = bool(cur and cur.get("is_user_controlled") and owns_turn and not self._defense_pending and not b.get("incoming_attacks", {}).get(cur["id"]))
        _cur_char = cur.get("char_ref") if cur else None
        _senzu_count = int((_cur_char or {}).get("inventory", {}).get("senzu_bean", 0))
        self.combat_senzu_btn.config(text=f"Use Senzu Bean ({_senzu_count})", state="normal" if can_attack_now and _senzu_count > 0 else "disabled")
        _can_rest = bool(cur and int(cur.get("fatigue", 0)) >= 20 and int(cur.get("stam", 0)) < int(cur.get("max_stam", 1)))
        self.combat_rest_btn.config(state="normal" if can_attack_now and _can_rest else "disabled")
        for _btn_name in ("combat_flee_btn", "combat_end_early_btn"):
            _btn = getattr(self, _btn_name, None)
            if _btn: _btn.config(state="normal" if can_attack_now else "disabled")
        _has_scouter = any(v and ("scouter" in str(v).lower() or ITEMS_DB.get(v,{}).get("category")=="scouter") for v in (_cur_char or {}).get("equipped",{}).values())
        if hasattr(self, "combat_scouter_btn"): self.combat_scouter_btn.config(state="normal" if can_attack_now and _has_scouter else "disabled")

        user_skills = sorted(cur["skills"]) if cur else []
        phys_skills = [s for s in user_skills if SKILLS_DB.get(s, {}).get("kind") == "physical"]
        ki_skills = [s for s in user_skills if SKILLS_DB.get(s, {}).get("kind") != "physical"]

        for idx, sk_name in enumerate(phys_skills):
            sk_inf = SKILLS_DB[sk_name]
            est_dmg = self._compute_technique_damage(cur, sk_name) if cur else 0
            btn = ttk.Button(
                self.phys_frame,
                text=sk_name,
                state="normal" if can_attack_now else "disabled",
                command=lambda s=sk_name: self.player_use_combat_skill(s, get_selected_target_id()),
            )
            self.combat_attack_buttons.append(btn)
            btn.grid(row=idx // 2, column=idx % 2, sticky="ew", padx=3, pady=2)
            self.phys_frame.columnconfigure(idx % 2, weight=1)
            tip_text = (
                f"{sk_name} [Physical]\n"
                f"Stamina Cost: {self._scaled_combat_cost(cur, 'stam', sk_inf.get('stam_cost', 8)) if cur else sk_inf.get('stam_cost',8)} | Ki Recovery: {int(cur.get('max_ki',200)*(sk_inf.get('ki_regen',0)/200.0)) if cur and sk_inf.get('ki_regen',0) else 0}\n"
                f"Estimated Damage: {est_dmg:,}\n"
                f"Effect: {sk_inf.get('desc', '')}"
            )
            ToolTip(btn, tip_text)

        for idx, sk_name in enumerate(ki_skills):
            sk_inf = SKILLS_DB[sk_name]
            est_dmg = self._compute_technique_damage(cur, sk_name) if cur else 0
            cd_left = self._cooldown_left(cur, sk_name) if cur else 0
            btn = ttk.Button(
                self.ki_frame,
                text=f"{sk_name}  [CD {cd_left}]" if cd_left else sk_name,
                state="normal" if can_attack_now and not cd_left and not (sk_name == "Multi-Form Technique" and cur and cur.get("multi_form_used")) else "disabled",
                command=lambda s=sk_name: self.player_use_combat_skill(s, get_selected_target_id()),
            )
            self.combat_attack_buttons.append(btn)
            btn.grid(row=idx // 2, column=idx % 2, sticky="ew", padx=3, pady=2)
            self.ki_frame.columnconfigure(idx % 2, weight=1)
            dmg_line = f"Estimated Damage: {est_dmg:,}\n" if sk_inf.get("kind") == "ki" else ""
            stamina_line = f"Stamina Recovery: +{max(1,int(cur.get('max_stam',200)*0.06)):,}\n" if sk_inf.get("kind") == "utility" and cur else ""
            tip_text = (
                f"{sk_name} [{sk_inf.get('kind', 'ki').upper()}]\n"
                f"Ki Cost: {self._scaled_combat_cost(cur, 'ki', sk_inf.get('ki_cost', 10)) if cur and sk_inf.get('ki_cost',0) else sk_inf.get('ki_cost',10)}\n"
                f"Cooldown: {self._technique_cooldown(sk_inf, sk_name)} turn(s)\n"
                f"{stamina_line}{dmg_line}"
                f"Effect: {sk_inf.get('desc', '')}"
            )
            ToolTip(btn, tip_text)

        self.set_readonly_text(self.combat_log_txt, "\n".join(b["combat_log"][-35:]) + "\n")
        self.combat_log_txt.see(tk.END)
        if self.net_role == "host":
            self.broadcast_state_to_clients()

    def _invite_player_by_name(self, name):
        if name == self.char()["name"] or name in self.party_members: return
        target=next((x for x in self.state.get("characters",[]) if x.get("name")==name),None)
        if self.net_role == "client":
            if target and target.get("owner_session_id"):
                self._net_send(self.net_sock,{"type":"party_invite","target_session_id":target["owner_session_id"]})
                self.log(f"Sent a party invitation to {name}.")
            return
        if self.net_role == "host" and target and target.get("owner_session_id") not in (None,"host"):
            invite_id=uuid.uuid4().hex
            self.net_pending_invites[invite_id]={"from":"host","to":target["owner_session_id"]}
            self._send_to_session(target["owner_session_id"],{"type":"party_invite","invite_id":invite_id,"from_name":self.char()["name"]})
            return
        if name not in self.party_members: self.party_members.append(name)
        self.refresh_all()
        self.log(f"Invited {name} to your party!")

    def invite_to_party_dialog(self):
        if not self.can_act():
            return
        if self.net_role == "solo":
            others = [ch["name"] for ch in self.state["characters"] if ch["name"] != self.char()["name"]]
        else:
            online_ids=set(self.net_players.keys())
            others=[ch["name"] for ch in self.state["characters"] if ch["name"] != self.char()["name"] and ch.get("owner_session_id") in online_ids and ch.get("owner_session_id") != self.net_session_id]
        if not others:
            messagebox.showinfo("No Other Fighters", "Create or connect with another character to form a party.")
            return
        pick = simpledialog.askstring("Invite to Party", f"Enter fighter name ({', '.join(others)}):")
        if pick and pick.strip() in others:
            self._invite_player_by_name(pick.strip())

    def kick_party_member_dialog(self):
        if not self.party_members: return
        rem=simpledialog.askstring("Remove Party Member",f"Enter a member to remove: {', '.join(self.party_members)}")
        if not rem or rem not in self.party_members: return
        target=next((x for x in self.state.get("characters",[]) if x.get("name")==rem),None)
        if self.net_role == "client" and target and target.get("owner_session_id"):
            self._net_send(self.net_sock,{"type":"party_kick","target_session_id":target["owner_session_id"]})
            return
        if self.net_role == "host" and target and target.get("owner_session_id"):
            party=self.net_parties.get("host",{})
            if target["owner_session_id"] in party.get("members",[]):
                party["members"].remove(target["owner_session_id"]); self.broadcast_state_to_clients()
                return
        self.party_members.remove(rem); self.refresh_all(); self.log(f"Removed {rem} from the party.")

    def disband_party(self):
        if self.net_role == "client":
            leader=next((lead for lead,party in self.net_parties.items() if lead==self.net_session_id or self.net_session_id in party.get("members",[])),None)
            if leader == self.net_session_id:
                self._net_send(self.net_sock,{"type":"party_disband"})
            else:
                self._net_send(self.net_sock,{"type":"party_leave"})
        elif self.net_role == "host":
            leader=next((lead for lead,party in self.net_parties.items() if lead=="host" or "host" in party.get("members",[])),None)
            if leader == "host": self.net_parties.pop("host",None)
            elif leader: self.net_parties[leader]["members"]=[x for x in self.net_parties[leader].get("members",[]) if x!="host"]
            self._sync_party_names(); self.broadcast_state_to_clients()
        else:
            self.party_members.clear()
        self.refresh_all(); self.log("Party disbanded or left.")

    def full_moon_action(self):
        if not self.can_act():
            return
        c = self.char()
        if c.get("planet") != "Earth":
            messagebox.showinfo("No Full Moon", "The Oozaru transformation can only be triggered by Earth's Full Moon.")
            return
        m_act, _rem, _ph = self.get_lunar_phase_info(planet="Earth")
        if not m_act:
            messagebox.showinfo("No Full Moon", "The Full Moon is not currently out.")
            return
        if c["race"] != "Saiyan":
            messagebox.showinfo("Lunar Gaze", "You gaze up at the bright Full Moon.")
            return
        c["active_transform"] = "Great Ape (Oozaru)"
        self.save_state()
        self.push_client_state()
        self.refresh_all()
        self.log(f"ROOOAAAR! {c['name']} absorbed Blutz Waves and transformed into Great Ape (Oozaru)!")

    def run_budokai(self):
        if not self.can_act():
            return
        c = self.char()
        now = time.time()
        b_act, _b_rem, _in_gr, _gr_rem, *_ = self.get_event_statuses(now, c.get("planet", "Earth"))
        if not b_act:
            messagebox.showinfo("Budokai Closed", "The World Tournament is not active right now.")
            return
        slot = int(now // BUDOKAI_CYCLE_SECONDS)
        if self.budokai_slot_index == slot and self.budokai_completed_for_slot:
            messagebox.showinfo("Already Completed", "You already competed in this Budokai Tenkaichi bracket!")
            return
        self.budokai_slot_index = slot
        self.budokai_completed_for_slot = True

        pl = compute_pl(c, ignore_suppression=True)
        ai_opp = random.choice(AI_BUDOKAI_NAMES)
        final_pl = random.randint(1800, 14000)
        if pl >= final_pl:
            c["zeni"] += 50000
            c["tournament_wins"] = c.get("tournament_wins", 0) + 1
            self.state["budokai_champion"] = c["name"]
            self.grant_xp(c, 1500)
            self.log(f"BUDOKAI CHAMPION! {c['name']} defeated {ai_opp} in the finals and won 50,000 Zeni!")
            messagebox.showinfo("Budokai Champion!", f"Congratulations {c['name']}!\nYou won the World Tournament and 50,000 Zeni!")
        else:
            self.grant_xp(c, 350)
            self.log(f"Eliminated in the Budokai finals by {ai_opp} (PL {final_pl:,}). Earned +350 XP!")
            messagebox.showinfo("Tournament Result", f"Fought valiantly, but {ai_opp} (PL {final_pl:,}) knocked you out of the ring!")
        self.save_state()
        self.push_client_state()
        self.refresh_all()

    def fuse_dialog(self):
        messagebox.showinfo("Fusion", "Equip Potara Earrings Pair in Inventory and partner with an ally in your party to fuse!")

    def on_switch_char(self, _evt=None):
        idx = self.char_combo.current()
        if 0 <= idx < len(self.state["characters"]):
            self.is_training = False
            self.is_resting = False
            self.active_idx = idx
            self.save_state()
            self.refresh_all()

    def save_and_notify(self):
        self.save_state()
        self.log("Game progress saved to dbuj3_save.json.")

    def export_save(self):
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON", "*.json")])
        if path:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.state, f, indent=2)
            self.log(f"Exported save file to {path}.")

    def _tick_loop_body(self):
        if self.has_created_char and self.state["characters"]:
            now = time.time()
            c = self.char()
            if self.net_role != "client" and self._update_korin_senzu_growth(now):
                self.save_state()
                self.broadcast_state_to_clients()
            ensure_char_defaults(c)
            if c.get("healing_chamber_until", 0) > now:
                _tier=max(1,int(c.get("healing_chamber_tier",1)))
                _heal_rate=0.25*_tier
                c["hp"]=min(get_max_hp(c),int(c.get("hp",0))+max(1,int(get_max_hp(c)*_heal_rate/100)))
                _last_chamber_tick=float(c.get("healing_chamber_last_tick",0) or 0)
                if now-_last_chamber_tick >= max(30,120//_tier):
                    c["healing_chamber_last_tick"]=now
                    for _part,_entries in list(c.setdefault("injury_map",{}).items()):
                        for _inj in list(_entries):
                            _inj["days_remaining"]=max(0,int(_inj.get("days_remaining",1))-max(1,_tier))
                            if _inj["days_remaining"]<=0: _entries.remove(_inj)
                        if not _entries: c["injury_map"].pop(_part,None)
                    c["injuries"]=[f"{_part}: {_inj.get('type','Injury')}" for _part,_entries in c.get("injury_map",{}).items() for _inj in _entries]
            elif c.get("healing_chamber_until",0):
                c["healing_chamber_until"]=0; c["healing_chamber_tier"]=0
                self.is_resting=False
                self.log(f"{c['name']} finishes the healing chamber session.")

            if c.get("travel_until", 0.0) > 0 and now >= c["travel_until"]:
                dest_p = c.get("travel_dest_planet") or c["planet"]
                dest_a = c.get("travel_dest_area") or list(PLANETS[dest_p]["areas"].keys())[0]
                c["planet"] = dest_p
                c["area"] = dest_a
                c["sub_area"] = None
                c["travel_until"] = 0.0
                c["travel_dest_planet"] = None
                c["travel_dest_area"] = None
                if getattr(self,"_space_stars",None):
                    try: self._space_stars.destroy()
                    except Exception: pass
                    self._space_stars=None
                self.log(f"TOUCHDOWN! Your spaceship landed at {dest_a} on Planet {dest_p}!")
                self.save_state()
                self.push_client_state()

            if self.is_training and now >= c.get("travel_until", 0.0):
                if now - self.last_train_tick >= 5.0:
                    self.last_train_tick = now
                    self._perform_training_tick()
            if now-getattr(self,"_last_gravity_narration",0)>=5.0:
                self._last_gravity_narration=now
                _home=self._is_inside_owned_home(c)
                _grav=float(_home.get("gravity_setting",_home.get("gravitron",1))) if _home and _home.get("gravitron") and _home.get("gravity_enabled",True) else (float(c.get("ship_gravity_setting",c.get("ship_gravitron",1))) if c.get("ship_gravitron") and c.get("ship_gravity_enabled",False) else 1.0)
                if _grav>1.0 and c.get("alive",True):
                    _safe=max(2,int(math.sqrt(max(1,compute_pl(c,ignore_suppression=True))/100)))
                    if _grav<=_safe*0.35: _msg="You navigate through the gravity effortlessly."
                    elif _grav<=_safe*0.65: _msg="The increased gravity presses against your shoulders, but your stance remains steady."
                    elif _grav<=_safe: _msg="Every movement takes effort; your muscles strain under the crushing gravity."
                    else:
                        _msg="Your knees buckle as the gravity overwhelms your body. Your vision begins to fade."
                        c["hp"]=max(0,int(c.get("hp",0))-max(1,int(get_max_hp(c)*0.18)))
                        if c["hp"]<=0:
                            c["alive"]=False; self.log(f"{c['name']} was crushed by the Gravitron's {int(_grav)}xG field!")
                    self.log(f"[Gravitron {int(_grav)}xG] {_msg}")

            if c.get("bathing_until",0) > now and (c.get("planet"),c.get("area"),c.get("sub_area")) == (c.get("bath_house_planet"),c.get("bath_house_area"),c.get("bath_house_sub_area")):
                c["hygiene"] = min(100.0, float(c.get("hygiene",0)) + 0.85)
            elif c.get("bathing_until",0) > now:
                c["bathing_until"] = 0.0
                c["bath_house_sub_area"] = None
                self.log(f"{c['name']} left the bathing area and stopped bathing.")
            elif c.get("bathing_until",0) and now >= c.get("bathing_until",0):
                c["bathing_until"] = 0.0
                c["bath_house_sub_area"] = None
                c["sub_area"] = None
                self.log(f"{c['name']} finished bathing and left the bath house feeling refreshed.")
            if c.get("bath_scent_until",0) and now >= c.get("bath_scent_until",0):
                c["bath_scent"] = ""; c["bath_scent_until"] = 0.0
            if c.get("active_transform") and c.get("alive", True) and now - getattr(self, "_last_transform_ki_tick", 0) >= 5.0:
                self._last_transform_ki_tick = now
                form = c.get("active_transform")
                mastery = max(0, min(100, int(c.get("transform_mastery",{}).get(form,0))))
                maintenance_rates = {"Super Saiyan":0.00030,"Super Saiyan Second Grade":0.00045,"Super Saiyan Third Grade":0.00075,"Super Saiyan Full Power":0.00015,"Super Saiyan 2":0.00060,"Super Saiyan 3":0.00120}
                form_mult = float(next((m for n,r,m in RACES.get(c.get("race"),{}).get("transforms",[]) if n == form),1.0))
                rate = maintenance_rates.get(form, 0.00020 + math.log10(max(1.0,form_mult))*0.00025)
                upkeep = 0 if mastery >= 100 else max(1, int(math.ceil(get_max_ki(c) * rate * (1.0-mastery/100.0) * 5.0)))
                live_cmb = next((x for x in (self.active_battle or {}).get("combatants",[]) if x.get("char_ref") is c), None)
                ki_now = live_cmb.get("ki",0) if live_cmb else c.get("ki_pool",0)
                if ki_now >= upkeep:
                    if live_cmb: live_cmb["ki"] = max(0, live_cmb["ki"]-upkeep)
                    else: c["ki_pool"] = max(0, c["ki_pool"]-upkeep)
                else:
                    c["active_transform"] = None
                    if live_cmb:
                        base_char = {**c, "active_transform":None, "power_up_active":False}
                        base_stats = get_effective_stats(base_char)
                        _multi_scale = 1.0/3.0 if live_cmb.get("multi_form_active") else 1.0
                        _power_effect = live_cmb.get("status_effects",{}).get("Power Up",{})
                        _power_scale = float(_power_effect.get("multiplier",1.0))
                        _base_stat_values = {"str":base_stats["str"],"spd":base_stats["spd"],"ki_stat":base_stats["ki"],"vit":base_stats["vit"]}
                        for stat_key, base_value in _base_stat_values.items(): live_cmb[stat_key] = max(1,int(round(base_value*_multi_scale*_power_scale)))
                        _recalc_char = {**base_char,"stats":{"str":live_cmb["str"],"spd":live_cmb["spd"],"ki":live_cmb["ki_stat"],"vit":live_cmb["vit"]}}
                        live_cmb["pl"] = compute_pl(_recalc_char, ignore_suppression=True); live_cmb["base_pl"] = live_cmb["pl"]
                        live_cmb["max_hp"] = get_max_hp(base_char); live_cmb["max_ki"] = get_max_ki(base_char); live_cmb["max_stam"] = get_max_stamina(base_char)
                        live_cmb["ki"] = min(live_cmb.get("ki",0), live_cmb["max_ki"])
                    self.log(f"{c['name']} could no longer sustain {form} and reverted to Base form. (100 Mastery eliminates upkeep.)")
            # Passive needs decay is independent for each need and each character.
            # Timers are stored on the character so idle play and character switching work reliably.
            for _need_key, _next_key in (("hunger", "_hunger_next_tick"), ("thirst", "_thirst_next_tick"), ("sleep", "_fatigue_next_tick")):
                _next_at = float(c.get(_next_key, 0) or 0)
                if _next_at <= 0:
                    c[_next_key] = now + random.uniform(75.0, 150.0)
                elif now >= _next_at:
                    c[_need_key] = max(0.0, float(c.get(_need_key, 100)) - random.uniform(1.0, 4.0))
                    c[_next_key] = now + random.uniform(75.0, 150.0)
            # Hygiene continues to drift down slowly, independently of the three survival needs.
            if now - float(c.get("_hygiene_next_tick", 0) or 0) >= 60.0:
                c["hygiene"] = max(0.0, float(c.get("hygiene", 100)) - random.uniform(0.05, 0.15))
                c["_hygiene_next_tick"] = now + 60.0
            if now - getattr(self,"_last_injury_tick",0) >= 3600:
                self._last_injury_tick=now
                for _part,_list in c.get("injury_map",{}).items():
                    for _inj in list(_list):
                        _inj["days_remaining"]=max(0,int(_inj.get("days_remaining",1))-1)
                        if _inj["days_remaining"]<=0: _list.remove(_inj)
                c["injuries"]=[f"{_part}: {_inj.get('type','Injury')}" for _part,_list in c.get("injury_map",{}).items() for _inj in _list]
                if c.get("race") not in ("Saiyan",) and c.get("appearance",{}).get("hair_style") not in (None,"Bald","None"):
                    c["hair_growth"]=min(100.0,float(c.get("hair_growth",0))+0.05)
                if c.get("race")=="Namekian":
                    # Namekian cellular regeneration slowly restores severed extremities.
                    for _part,_list in c.get("injury_map",{}).items():
                        for _inj in list(_list):
                            if _inj.get("type")=="Severed Limb": _inj["days_remaining"]=max(0,_inj.get("days_remaining",1)-1)

            if not self.active_battle:
                if c.get("alive", True) and not c.get("bathing_until") and now - getattr(self, "_last_hygiene_tick", 0) >= 60:
                    self._last_hygiene_tick = now
                    c["hygiene"] = max(0.0, float(c.get("hygiene",100)) - 0.15)
                m_hp = get_max_hp(c)
                m_ki = get_max_ki(c)
                m_st = get_max_stamina(c)
                rec_mult = 3.0 if self.is_resting else 1.0
                c["hp"] = min(m_hp, c["hp"] + max(1.0, m_hp * 0.015 * rec_mult))
                _form_mastery = int(c.get("transform_mastery",{}).get(c.get("active_transform"),0)) if c.get("active_transform") else 100
                _ki_regen_rate = 0.0 if c.get("active_transform") and _form_mastery < 100 else 0.025
                if _ki_regen_rate > 0:
                    c["ki_pool"] = min(m_ki, c["ki_pool"] + max(1.0, m_ki * _ki_regen_rate * rec_mult))
                c["stamina_pool"] = min(m_st, c["stamina_pool"] + max(1.0, m_st * 0.025 * rec_mult))
                if self.is_resting:
                    bed_bonus = 2.5 if self._area_has_bed(c) else 1.2
                    c["sleep"] = min(100, c["sleep"] + bed_bonus)

            for p_k, p_obj in list(self.state.get("planet_destroyed", {}).items()):
                if p_obj.get("pending_ts") and not p_obj.get("destroyed") and now >= p_obj["pending_ts"]:
                    p_obj["destroyed"] = True
                    p_obj["pending_ts"] = None
                    self.log(f"PLANET {p_k.upper()} HAS BEEN OBLITERATED BY {p_obj.get('attacker', 'an unknown force')}!")
                    for ch in self.state["characters"]:
                        if ch["planet"] == p_k and ch.get("alive", True):
                            death_planet, death_area = ch.get("planet", p_k), ch.get("area", "West City")
                            ch["alive"] = False
                            ch["last_death_loc"] = (death_planet, death_area)
                            self._drop_carried_dragonballs(ch, death_planet, death_area)
                            dest_planet, dest_area = self._afterlife_destination(ch)
                            ch["planet"], ch["area"] = dest_planet, dest_area
                            ch["sub_area"] = None
                            self.log(f"{ch['name']} perished with the destruction of {p_k}. King Yemma directed the soul to {dest_area}.")

            for a_k, a_obj in list(self.state.get("world_damage", {}).items()):
                if a_obj.get("pending_ts") and not a_obj.get("destroyed") and now >= a_obj["pending_ts"]:
                    a_obj["destroyed"] = True
                    a_obj["pending_ts"] = None
                    self.log(f"AREA {a_k} HAS BEEN DESTROYED BY {a_obj.get('attacker', 'an unknown force')}!")

            self._update_invasion_event(now)
            self._update_dragonball_timers(now)
            for _ch in self.state.get("characters", []):
                if _ch.get("active_transform") == "Great Ape (Oozaru)":
                    _moon, _remain, _phase = self.get_lunar_phase_info(now, _ch.get("planet", "Earth"))
                    if _ch.get("race") != "Saiyan" or not _moon:
                        _ch["active_transform"] = None
                        self.log(f"{_ch.get('name','Saiyan')} reverted from Oozaru as Earth's Full Moon faded or was no longer visible.")
            self.refresh_all()

    def tick_loop(self):
        # Always reschedule the world clock, even if one subsystem raises an exception.
        try:
            self._tick_loop_body()
            self._last_tick_error = None
        except Exception as exc:
            import traceback
            signature = f"{type(exc).__name__}: {exc}"
            if signature != getattr(self, "_last_tick_error", None):
                self._last_tick_error = signature
                traceback.print_exc()
                try:
                    self.log(f"[World Clock Warning] A background update failed and was recovered: {signature}")
                except Exception:
                    pass
        finally:
            try:
                if self.root.winfo_exists():
                    self.root.after(1000, self.tick_loop)
            except Exception:
                pass


class ASCIIWorldBranch:
    """Isolated ASCII planet/local world and reusable in-game map maker."""
    TILE_W = 12
    TILE_H = 16
    BLOCKED_TILES = frozenset(('wall', 'wall_brick_red', 'wall_brick_dark', 'wall_brick_light', 'wall_brick_gray', 'wall_brick_white', 'wall_brick_moss', 'wall_wood_plank', 'wall_wood_dark', 'wall_wood_painted', 'wall_wood_log', 'wall_wood_panel', 'wall_concrete', 'wall_concrete_yellow', 'wall_concrete_red', 'wall_concrete_brown', 'wall_concrete_blue', 'wall_concrete_purple', 'void', 'wall_concrete_dark', 'wall_concrete_rough', 'wall_concrete_reinforced', 'wall_concrete_block', 'wall_brick_tan', 'wall_brick_brown', 'wall_brick_blue', 'wall_brick_black', 'wall_brick_pattern', 'wall_wood_cedar', 'wall_wood_white', 'wall_wood_red', 'wall_wood_bamboo', 'wall_wood_shingle', 'wall_concrete_white', 'wall_concrete_tan', 'wall_concrete_cracked', 'wall_concrete_brutalist', 'wall_stone_masonry', 'wall_stone_cobble', 'wall_metal_industrial', 'wall_glass_frosted', 'wall_glass_dark', 'furniture_chair_wood', 'furniture_chair_modern', 'furniture_chair_office', 'furniture_chair_dining', 'furniture_chair_folding', 'furniture_chair_cushioned', 'furniture_bench', 'furniture_desk_wood', 'furniture_desk_executive', 'furniture_desk_computer', 'furniture_desk_school', 'furniture_desk_corner', 'furniture_stool', 'furniture_armchair', 'furniture_sofa', 'furniture_loveseat', 'furniture_table_wood', 'furniture_table_round', 'furniture_table_glass', 'furniture_desk', 'furniture_counter', 'furniture_reception', 'furniture_bed_single', 'furniture_bed_double', 'furniture_bunk_bed', 'furniture_cabinet', 'furniture_bookshelf', 'furniture_wardrobe', 'furniture_shelf', 'furniture_fridge', 'furniture_stove', 'furniture_sink', 'furniture_tv', 'furniture_computer', 'furniture_arcade', 'furniture_potted_plant', 'furniture_lamp', 'furniture_fireplace', 'furniture_vending', 'furniture_locker', 'furniture_training_bag', 'furniture_capsule_pod', 'bush_green', 'bush_dark', 'bush_flowering', 'bush_berry', 'bush_round', 'bush_tropical', 'display_armor_saiyan_classic', 'display_armor_saiyan_elite', 'display_armor_saiyan_blue', 'display_armor_saiyan_black', 'display_armor_frieza_force', 'display_armor_saiyan_royal', 'display_gi_turtle_orange', 'display_gi_turtle_blue', 'display_gi_crane_red', 'display_gi_purple', 'display_gi_black', 'display_gi_white', 'display_mannequin', 'display_mannequin_male', 'display_mannequin_female', 'display_mannequin_saiyan_classic', 'display_mannequin_saiyan_elite', 'display_mannequin_saiyan_blue', 'display_mannequin_saiyan_royal', 'display_mannequin_gi_orange', 'display_mannequin_gi_blue', 'display_mannequin_gi_red', 'display_mannequin_gi_purple', 'display_scouter_red', 'display_scouter_green', 'display_scouter_blue', 'display_scouter_yellow', 'display_scouter_purple', 'display_scouter_white', 'furniture_shelf_metal', 'furniture_shelf_wood', 'furniture_shelf_glass', 'furniture_shelf_wall_long', 'furniture_shelf_armory', 'furniture_shelf_retail', 'water', 'deep_water', 'water_river', 'water_lake', 'water_pond', 'mountain', 'cliff_edge', 'boulder', 'pine_tree', 'autumn_tree', 'lava'))
    MAP_W = 48
    MAP_H = 24
    TILE_INFO = {
        "grass": (".", "#86a789", "Grass"), "road": ("=", "#c7b69a", "Road"),
        # Natural procedural-generation palette. Ground variants are walkable;
        # water and major rock formations are treated as impassable below.
        "grass_light": (".", "#a3c995", "Light meadow grass"),
        "grass_dark": (".", "#557b4f", "Deep forest grass"),
        "grass_patchy": (";", "#91a96b", "Patchy grass"),
        "grass_overgrown": ('"', "#668b45", "Overgrown grass"),
        "grass_dry": (".", "#b2a56a", "Dry yellow grass"),
        "dirt": ("·", "#9b7653", "Packed earth"),
        "dirt_muddy": ("·", "#6f513d", "Muddy earth"),
        "dirt_red": ("·", "#a65e45", "Red earth"),
        "gravel": (";", "#929292", "Loose gravel"),
        "rocky_ground": (";", "#777b80", "Rocky ground"),
        "sand_pale": (":", "#ead7a1", "Pale beach sand"),
        "sand_red": (":", "#c87955", "Red desert sand"),
        "water_river": ("~", "#38bdf8", "Shallow river water"),
        "water_lake": ("≈", "#0284c7", "Deep lake water"),
        "water_pond": ("~", "#60a5fa", "Small pond water"),
        "shore_sand": ("·", "#d8c18b", "Sandy shoreline"),
        "shore_pebbles": (";", "#a3a3a3", "Pebble shoreline"),
        "reeds": ("♨", "#a3a34a", "Water reeds"),
        "wildflowers": ("✿", "#f0abfc", "Wildflowers"),
        "fern": ("♣", "#65a30d", "Fern cluster"),
        "fallen_log": ("≋", "#92400e", "Fallen log"),
        "boulder": ("●", "#78716c", "Large boulder"),
        "pine_tree": ("♠", "#15803d", "Pine tree"),
        "autumn_tree": ("♣", "#c2410c", "Autumn tree"),
        # Modern urban street and sidewalk palette. Marking tiles are walkable
        # overlays that can be painted in horizontal or vertical road layouts.
        "street_asphalt": ("▓", "#64748b", "Modern asphalt street"),
        "street_asphalt_dark": ("▒", "#475569", "Dark asphalt street"),
        "street_asphalt_worn": ("░", "#94a3b8", "Worn / patched asphalt"),
        "sidewalk_concrete": ("▪", "#cbd5e1", "Concrete sidewalk"),
        "sidewalk_slab": ("▦", "#a8b2bd", "Sidewalk paving slabs"),
        "sidewalk_curb": ("▰", "#e2e8f0", "Raised curb / sidewalk edge"),
        "street_yellow_h": ("━", "#facc15", "Yellow street stripe — horizontal"),
        "street_yellow_v": ("┃", "#facc15", "Yellow street stripe — vertical"),
        "street_double_yellow_h": ("═", "#facc15", "Double yellow stripe — horizontal"),
        "street_double_yellow_v": ("║", "#facc15", "Double yellow stripe — vertical"),
        "street_yellow_dash_h": ("┄", "#fbbf24", "Dashed yellow stripe — horizontal"),
        "street_yellow_dash_v": ("┆", "#fbbf24", "Dashed yellow stripe — vertical"),
        # Elevation, cave, waterfall and aquatic-floor tiles.
        "hill_grass": (";", "#8da96c", "Elevated grassy slope"),
        "slope_up": ("▲", "#e5e7eb", "Ramp leading up to higher elevation"),
        "slope_down": ("▼", "#e5e7eb", "Ramp leading down to lower elevation"),
        "stairs": ("≡", "#d6d3d1", "Elevation stairs"),
        "highland_grass": ("∴", "#7c9863", "Highland plateau"),
        "cliff_face": ("║", "#a1a1aa", "Vertical cliff face"),
        "cliff_edge": ("╱", "#cbd5e1", "Cliff edge / drop-off"),
        "mountain_scree": ("∴", "#9ca3af", "Mountain scree"),
        "snow_peak": ("♢", "#e0f2fe", "Snow-covered summit"),
        "cave_entrance": ("Ω", "#a78bfa", "Cave entrance"),
        "cave_floor": ("·", "#78716c", "Cave floor"),
        "cave_wall": ("▓", "#57534e", "Cave wall"),
        "cave_crystal": ("♦", "#67e8f9", "Cave crystal formation"),
        "cave_stalagmite": ("▲", "#a8a29e", "Stalagmite"),
        "cave_stalactite": ("▼", "#a8a29e", "Stalactite"),
        "waterfall": ("║", "#7dd3fc", "Animated waterfall"),
        "ocean_floor": ("·", "#64748b", "Ocean floor"),
        "lake_floor": ("·", "#78716c", "Lake bed"),
        "riverbed": (";", "#a3a3a3", "River bed"),
        "underwater_rock": ("●", "#64748b", "Submerged rock"),
        "underwater_plant": ("♣", "#0f766e", "Submerged aquatic plant"),
        "wall": ("#", "#cbd5e1", "Basic wall"),
        # Expanded architectural wall palette. All wall variants are solid
        # and use the same collision rules as the original wall tile.
        "wall_brick_red": ("▦", "#b45309", "Red brick wall"),
        "wall_brick_dark": ("▦", "#7f1d1d", "Dark red brick wall"),
        "wall_brick_light": ("▦", "#d97757", "Light / weathered brick wall"),
        "wall_brick_gray": ("▦", "#9ca3af", "Gray brick wall"),
        "wall_brick_white": ("▦", "#e5e7eb", "White painted brick wall"),
        "wall_brick_moss": ("▦", "#78866b", "Aged mossy brick wall"),
        "wall_wood_plank": ("≡", "#c08457", "Natural wood plank wall"),
        "wall_wood_dark": ("≋", "#783f19", "Dark stained wood wall"),
        "wall_wood_painted": ("▤", "#60a5a5", "Painted timber wall"),
        "wall_wood_log": ("▥", "#a16207", "Horizontal log wall"),
        "wall_wood_panel": ("▥", "#d6a56d", "Decorative wood panel wall"),
        "wall_concrete": ("▩", "#9ca3af", "Smooth concrete wall"),
        "wall_concrete_yellow": ("▩", "#d6bd68", "Yellow concrete wall"),
        "wall_concrete_red": ("▩", "#b85c58", "Red concrete wall"),
        "wall_concrete_brown": ("▩", "#8b6548", "Brown concrete wall"),
        "wall_concrete_blue": ("▩", "#527fa8", "Blue concrete wall"),
        "wall_concrete_purple": ("▩", "#8765a8", "Purple concrete wall"),
        "void": (" ", "#090d16", "Blank void / empty space outside the map"),
        "wall_concrete_dark": ("▩", "#64748b", "Dark concrete wall"),
        "wall_concrete_rough": ("▩", "#a1a1aa", "Rough poured concrete wall"),
        "wall_concrete_reinforced": ("▩", "#71717a", "Reinforced concrete wall"),
        "wall_concrete_block": ("▦", "#b0b7bf", "Concrete block wall"),
        "wall_brick_tan": ("▦", "#c49a6c", "Tan brick wall"),
        "wall_brick_brown": ("▦", "#92400e", "Brown brick wall"),
        "wall_brick_blue": ("▦", "#64748b", "Blue glazed brick wall"),
        "wall_brick_black": ("▦", "#292524", "Black brick wall"),
        "wall_brick_pattern": ("▩", "#c2410c", "Decorative patterned brick wall"),
        "wall_wood_cedar": ("▥", "#b45309", "Cedar timber wall"),
        "wall_wood_white": ("▤", "#f5f5f4", "Whitewashed wood wall"),
        "wall_wood_red": ("▤", "#9f1239", "Red painted wood wall"),
        "wall_wood_bamboo": ("║", "#a3a34a", "Bamboo wall"),
        "wall_wood_shingle": ("▧", "#a16207", "Wood shingle wall"),
        "wall_concrete_white": ("▩", "#e5e7eb", "White concrete wall"),
        "wall_concrete_tan": ("▩", "#c4b5a5", "Tan concrete wall"),
        "wall_concrete_cracked": ("╳", "#78716c", "Cracked concrete wall"),
        "wall_concrete_brutalist": ("▥", "#52525b", "Brutalist concrete wall"),
        "wall_stone_masonry": ("▦", "#78716c", "Stone masonry wall"),
        "wall_stone_cobble": ("▧", "#a8a29e", "Cobblestone wall"),
        "wall_metal_industrial": ("▤", "#64748b", "Industrial metal wall"),
        "wall_glass_frosted": ("▥", "#67e8f9", "Frosted glass partition"),
        "wall_glass_dark": ("▥", "#0e7490", "Dark glass partition"),
        "door": ("+", "#fbbf24", "Door / entrance"),
        # Interior flooring palette: visually distinct but all walkable.
        "floor_plain": ("·", "#cbd5e1", "Plain indoor floor"),
        "floor_wood": ("≡", "#c08457", "Wood plank flooring"),
        "floor_dark_wood": ("≋", "#92400e", "Dark wood flooring"),
        "floor_stone": ("▪", "#9ca3af", "Stone flooring"),
        "floor_marble": ("◇", "#e5e7eb", "Marble flooring"),
        "floor_tile": ("▦", "#67e8f9", "Ceramic tile flooring"),
        "floor_carpet": ("░", "#c084fc", "Carpet flooring"),
        "floor_red_carpet": ("▒", "#f87171", "Red carpet flooring"),
        "floor_metal": ("▤", "#94a3b8", "Metal plating"),
        "floor_scifi": ("▥", "#22d3ee", "Futuristic / Capsule Corp flooring"),
        "floor_checker": ("▩", "#f8fafc", "Checkerboard flooring"),
        "floor_sandstone": ("▧", "#d6b77a", "Sandstone flooring"),
        "water": ("~", "#38bdf8", "Water"), "deep_water": ("≈", "#0284c7", "Deep water"),
        "tree": ("T", "#4ade80", "Tree"), "forest": ("♣", "#22c55e", "Forest"),
        "mountain": ("^", "#d1d5db", "Mountain"), "rock": ("o", "#9ca3af", "Rock"),
        "sand": (":", "#e7c98a", "Sand / desert"), "bridge": ("%", "#d6a56d", "Bridge"),
        "shop": ("S", "#f59e0b", "Shop"), "home": ("H", "#c4b5fd", "Home"),
        "training": ("D", "#fb923c", "Training facility"), "plaza": ("o", "#e2e8f0", "Plaza"),
        "hospital": ("+", "#fb7185", "Hospital"), "restaurant": ("R", "#fda4af", "Restaurant"),
        "capsule": ("C", "#67e8f9", "Capsule Corp / tech building"), "temple": ("Ω", "#c4b5fd", "Temple / shrine"),
        "dirt_road": ("-", "#b89b72", "Dirt road"), "farm": ("f", "#a3e635", "Farm / crops"),
        "fence": ("|", "#d6d3d1", "Fence"), "sign": ("!", "#fde68a", "Signpost"),
        "sign_wood": ("⚑", "#d6a56d", "Wooden sign"),
        "sign_hanging": ("⌑", "#fbbf24", "Hanging shop sign"),
        "sign_neon": ("▣", "#f0abfc", "Neon business sign"),
        "sign_street": ("↟", "#60a5fa", "Street name sign"),
        "sign_direction_n": ("↑", "#f8fafc", "North direction sign"),
        "sign_direction_s": ("↓", "#f8fafc", "South direction sign"),
        "sign_direction_e": ("→", "#f8fafc", "East direction sign"),
        "sign_direction_w": ("←", "#f8fafc", "West direction sign"),
        "sign_warning": ("⚠", "#facc15", "Warning sign"),
        "sign_stop": ("■", "#ef4444", "Stop sign"),
        "sign_information": ("i", "#38bdf8", "Information sign"),
        "sign_transit": ("T", "#34d399", "Transit / bus stop sign"),
        "sign_capsule": ("C", "#67e8f9", "Capsule Corp sign"),
        "sign_restroom": ("♙", "#c4b5fd", "Restroom sign"),
        "sign_exit": ("⇥", "#4ade80", "Exit sign"),
        # Interior furniture palette. Large furniture pieces are solid obstacles;
        # rugs and small decorative accents remain walkable.
        "furniture_chair_wood": ("♟", "#c08457", "Wooden chair"),
        "furniture_chair_modern": ("♟", "#64748b", "Modern chair"),
        "furniture_chair_office": ("♜", "#475569", "Office swivel chair"),
        "furniture_chair_dining": ("♟", "#a16207", "Dining chair"),
        "furniture_chair_folding": ("♧", "#94a3b8", "Folding chair"),
        "furniture_chair_cushioned": ("♜", "#7c3aed", "Cushioned chair"),
        "furniture_bench": ("▰", "#b45309", "Wooden bench"),
        "furniture_stool": ("◉", "#a16207", "Wooden stool"),
        "furniture_armchair": ("♜", "#b45309", "Armchair"),
        "furniture_sofa": ("▰", "#7c3aed", "Sofa / couch"),
        "furniture_loveseat": ("▰", "#db2777", "Loveseat"),
        "furniture_table_wood": ("▤", "#a16207", "Wooden table"),
        "furniture_table_round": ("◉", "#c08457", "Round table"),
        "furniture_table_glass": ("▱", "#67e8f9", "Glass coffee table"),
        "furniture_desk": ("▥", "#92400e", "Writing desk"),
        "furniture_desk_wood": ("▤", "#a16207", "Wooden office desk"),
        "furniture_desk_executive": ("▥", "#78350f", "Executive desk"),
        "furniture_desk_computer": ("▣", "#475569", "Computer desk"),
        "furniture_desk_school": ("▤", "#c08457", "School desk"),
        "furniture_desk_corner": ("⌜", "#92400e", "Corner desk"),
        "furniture_counter": ("▰", "#9ca3af", "Shop counter"),
        "furniture_reception": ("▰", "#c4b5fd", "Reception desk"),
        "furniture_bed_single": ("▱", "#93c5fd", "Single bed"),
        "furniture_bed_double": ("▰", "#60a5fa", "Double bed"),
        "furniture_bunk_bed": ("▤", "#38bdf8", "Bunk bed"),
        "furniture_cabinet": ("▥", "#b45309", "Storage cabinet"),
        "furniture_bookshelf": ("▤", "#a16207", "Bookshelf"),
        "furniture_wardrobe": ("▥", "#78350f", "Wardrobe"),
        "furniture_shelf": ("▤", "#d6a56d", "Wall shelf"),
        "furniture_fridge": ("▯", "#bae6fd", "Refrigerator"),
        "furniture_stove": ("▦", "#71717a", "Kitchen stove"),
        "furniture_sink": ("▱", "#67e8f9", "Kitchen sink"),
        "furniture_tv": ("▣", "#1f2937", "Television"),
        "furniture_computer": ("▣", "#22d3ee", "Computer workstation"),
        "furniture_arcade": ("▣", "#f0abfc", "Arcade cabinet"),
        "furniture_potted_plant": ("♣", "#4ade80", "Potted plant"),
        "furniture_lamp": ("♨", "#fef08a", "Standing lamp"),
        "furniture_rug": ("▧", "#c084fc", "Decorative rug (walkable)"),
        "furniture_mat": ("▧", "#d6a56d", "Entry mat (walkable)"),
        "furniture_fireplace": ("▥", "#f97316", "Fireplace"),
        "furniture_vending": ("▣", "#fb7185", "Vending machine"),
        "furniture_locker": ("▥", "#64748b", "Locker / changing room cabinet"),
        "furniture_training_bag": ("●", "#ef4444", "Training punching bag"),
        "furniture_capsule_pod": ("▣", "#67e8f9", "Capsule Corp sleep pod"),
        # Outdoor greenery / landscaping palette.
        "bush_green": ("♣", "#228b22", "Green leafy bush"),
        "bush_dark": ("♣", "#166534", "Dense dark-green bush"),
        "bush_flowering": ("✿", "#db2777", "Flowering bush"),
        "bush_berry": ("♣", "#be123c", "Berry bush"),
        "bush_round": ("❀", "#4d7c0f", "Round ornamental shrub"),
        "bush_tropical": ("♣", "#0f766e", "Tropical broadleaf bush"),
        # DBZ-inspired shop display armor and martial-arts uniforms.
        "display_armor_saiyan_classic": ("♜", "#d6d3d1", "Classic Saiyan battle armor — white plates and brown bodysuit"),
        "display_armor_saiyan_elite": ("♜", "#f8fafc", "Elite Saiyan armor — white plates with gold accents"),
        "display_armor_saiyan_blue": ("♜", "#2563eb", "Royal blue Saiyan battle armor"),
        "display_armor_saiyan_black": ("♜", "#334155", "Black tactical Saiyan armor"),
        "display_armor_frieza_force": ("♜", "#a78bfa", "Frieza Force battle suit — purple and white"),
        "display_armor_saiyan_royal": ("♜", "#fbbf24", "Saiyan royal guard armor — gold and white"),
        "display_gi_turtle_orange": ("♟", "#f97316", "Turtle School orange gi with blue undershirt"),
        "display_gi_turtle_blue": ("♟", "#2563eb", "Turtle School blue training gi"),
        "display_gi_crane_red": ("♟", "#dc2626", "Crane School red martial-arts gi"),
        "display_gi_purple": ("♟", "#9333ea", "Weighted purple martial-arts gi"),
        "display_gi_black": ("♟", "#292524", "Black martial-arts gi with sash"),
        "display_gi_white": ("♟", "#e5e7eb", "White martial-arts gi with colored belt"),
        # Full-size mannequins and pre-dressed outfit displays.
        "display_mannequin": ("♙", "#d6bfa5", "Plain clothing mannequin"),
        "display_mannequin_male": ("♙", "#c4a484", "Male-form clothing mannequin"),
        "display_mannequin_female": ("♙", "#d8b4a0", "Female-form clothing mannequin"),
        "display_mannequin_saiyan_classic": ("♜", "#d6d3d1", "Mannequin wearing classic Saiyan battle armor"),
        "display_mannequin_saiyan_elite": ("♜", "#f8fafc", "Mannequin wearing elite Saiyan armor"),
        "display_mannequin_saiyan_blue": ("♜", "#2563eb", "Mannequin wearing royal blue Saiyan armor"),
        "display_mannequin_saiyan_royal": ("♜", "#fbbf24", "Mannequin wearing Saiyan royal guard armor"),
        "display_mannequin_gi_orange": ("♟", "#f97316", "Mannequin wearing orange Turtle School gi"),
        "display_mannequin_gi_blue": ("♟", "#2563eb", "Mannequin wearing blue training gi"),
        "display_mannequin_gi_red": ("♟", "#dc2626", "Mannequin wearing red Crane School gi"),
        "display_mannequin_gi_purple": ("♟", "#9333ea", "Mannequin wearing purple weighted gi"),
        # Six colored scouter display tiles.
        "display_scouter_red": ("◉", "#ef4444", "Red-lens Saiyan scouter display"),
        "display_scouter_green": ("◉", "#22c55e", "Green-lens scouter display"),
        "display_scouter_blue": ("◉", "#3b82f6", "Blue-lens scouter display"),
        "display_scouter_yellow": ("◉", "#facc15", "Yellow-lens scouter display"),
        "display_scouter_purple": ("◉", "#a855f7", "Purple-lens scouter display"),
        "display_scouter_white": ("◉", "#e5e7eb", "White-lens scouter display"),
        # Additional retail and armory shelving.
        "furniture_shelf_metal": ("▤", "#94a3b8", "Industrial metal display shelving"),
        "furniture_shelf_wood": ("▤", "#a16207", "Wooden retail shelving"),
        "furniture_shelf_glass": ("▥", "#67e8f9", "Glass-front display shelf"),
        "furniture_shelf_wall_long": ("▤", "#c08457", "Long wall-mounted shelf"),
        "furniture_shelf_armory": ("▤", "#64748b", "Heavy-duty Saiyan armory rack"),
        "furniture_shelf_retail": ("▥", "#d6a56d", "Multi-tier shop merchandise shelf"),
        "lamp": ("i", "#fef08a", "Street lamp"), "flower": ("*", "#f0abfc", "Flowers"),
        "rubble": ("%", "#a8a29e", "Rubble"), "lava": ("^", "#f97316", "Lava"),
        "ice": ("_", "#bae6fd", "Ice / snow"), "cave": ("O", "#a1a1aa", "Cave entrance"),
        "waterfall": ("!", "#7dd3fc", "Waterfall"), "air_pad": ("A", "#93c5fd", "Landing pad"),
    }
    # Coordinate space follows the supplied Dragon Ball Z atlas: wide central
    # continent, western peninsula/landmass, north-west island and southern archipelago.
    WORLD_W, WORLD_H = 124, 98
    # Coordinates are projected from the reference map; fixed landmarks are not randomized.
    FIXED_LOCATIONS = {
        "Yunzabit Heights": (22, 12, "region"), "Yahh(o)": (19, 28, "region"),
        "Cell's Arrival": (27, 29, "landmark"), "Goku's Arrival From Namek": (43, 28, "landmark"),
        "Frieza's Arrival": (48, 31, "landmark"), "Cell's Game": (55, 28, "landmark"),
        "Ginger Town": (38, 34, "city"), "Buu's Pad": (28, 38, "landmark"),
        "West Capitol": (41, 45, "city"), "Parsely City": (47, 47, "city"),
        "Central Capital": (60, 37, "city"), "Roshi / Demon King / Piccolo Battle": (65, 44, "landmark"),
        "Korin's Tower": (13, 50, "landmark"), "Town Tao Steals Clothes": (17, 55, "landmark"),
        "Red Ribbon Army Headquarters": (11, 59, "landmark"), "Giran Village": (12, 67, "city"),
        "Namu Village": (15, 76, "city"), "Babidi's Spaceship": (25, 70, "landmark"),
        "Baba's Palace": (23, 79, "landmark"), "Pilaf's Duel with Goku": (23, 85, "landmark"),
        "North Capital": (71, 13, "city"), "Dr. Gero Lab": (75, 13, "landmark"),
        "Muscle Tower": (106, 10, "landmark"), "Jingle Village": (108, 17, "city"),
        "Silver Plateau": (112, 24, "region"), "East Capital": (105, 28, "city"),
        "Raditz Arrival": (96, 32, "landmark"), "Piccolo Meets Raditz": (85, 35, "landmark"),
        "Satan City": (96, 47, "city"), "Oolong's Path": (91, 53, "landmark"),
        "Pilaf Castle": (69, 54, "landmark"), "Gohan's Training Grounds": (62, 62, "landmark"),
        "Rabbit Gang's Path": (66, 65, "landmark"), "Frypan Mountain": (76, 67, "landmark"),
        "Grandpa Gohan's House": (99, 59, "landmark"), "Yamcha's Alternate Home": (86, 61, "landmark"),
        "Song Family Home": (93, 61, "landmark"), "Kame House": (98, 72, "landmark"),
        "Training Isle": (103, 76, "landmark"), "Pirates Cave": (109, 68, "landmark"),
        "Blue Company Base": (111, 75, "landmark"), "Penguin Village": (121, 72, "city"),
        "Cell Perfection": (88, 82, "landmark"), "Battle with #17": (93, 86, "landmark"),
        "South Capital": (58, 83, "city"), "Town Goku Buys": (61, 79, "landmark"),
        "Yajirobe Meets Goku": (51, 86, "landmark"), "Island #19 / #20 Appear": (62, 94, "landmark"),
        "Martial Arts Tournament": (68, 92, "landmark"),
        # Familiar gameplay hubs retained as stable names.
        "Orange Star City": (58, 83, "city"),
        "Central City": (60, 37, "city"), "Gingertown": (38, 34, "city"),
        "Mount Paozu": (76, 67, "landmark"), "Yamcha's Desert": (28, 38, "region"),
        "North District": (71, 13, "region"), "South District": (58, 83, "region"),
        "Kami's Lookout": (60, 37, "landmark"),
    }

    def __init__(self, win, app):
        self.win, self.app = win, app
        self.win.title("DBUJ3 — ASCII World Experimental Branch")
        self.win.geometry("1280x820")
        self.win.configure(bg="#0c101a")
        self.win.transient(app.root)
        self.mode, self.view = "play", "planet"
        self.player = list(self.FIXED_LOCATIONS["West Capitol"][:2])
        self.world_seed = self._load_world_seed()
        self.world_map_path = Path(__file__).resolve().parent / "dbuj3_ascii_branch_data" / "world_map.json"
        self.world = self._generate_world(self.world_seed)
        try:
            if self.world_map_path.exists():
                saved_world = json.loads(self.world_map_path.read_text(encoding="utf-8"))
                candidate = saved_world.get("tiles", [])
                if len(candidate) == self.WORLD_H and all(len(row) == self.WORLD_W for row in candidate) and all(ch in set(["~", "≈", "^", '"', ":", ".", "@", "*"]) for row in candidate for ch in row):
                    self.world = candidate
        except Exception:
            pass
        self.selected_tool = tk.StringVar(value="grass")
        # Required by the Paint Shape combobox. Without this variable,
        # _build_ui raises AttributeError and aborts creation of every
        # Map Maker control below the Paint shape label.
        self.paint_shape = tk.StringVar(value="Brush")
        self.selected_npc = tk.StringVar(value="New NPC")
        self.entity_type = tk.StringVar(value="npc")
        self.object_name = tk.StringVar(value="Street Lamp")
        self.status = tk.StringVar(value="Earth — explore the world map or open the Map Maker.")
        self.coordinate_status = tk.StringVar(value="Tile: —, —")
        self._placement_mode = None
        self._paint_anchor = None
        self._paint_last = None
        self.editor_tool = tk.StringVar(value="Paint")
        self.show_grid = tk.BooleanVar(value=False)
        self.show_coords = tk.BooleanVar(value=False)
        self.layer_visibility = {"terrain": tk.BooleanVar(value=True), "architecture": tk.BooleanVar(value=True), "decor": tk.BooleanVar(value=True), "entities": tk.BooleanVar(value=True)}
        self.tile_search = tk.StringVar(value="")
        self.brush_size = tk.IntVar(value=1)
        self.favorites = set()
        self.recent_tiles = []
        self._undo_stack = []
        self._redo_stack = []
        self._selection_anchor = None
        self._selection = None
        self._clipboard = None
        self._move_entity_index = None
        self._zoom = 1.0
        self._playtest_return = False
        self.active_layer = tk.StringVar(value="Ground")
        self.layer_locked = {name: tk.BooleanVar(value=False) for name in ("Ground", "Ground Details", "Structures", "Objects", "Entities", "Overhead")}
        self.layer_visible = {name: tk.BooleanVar(value=True) for name in ("Ground", "Ground Details", "Structures", "Objects", "Entities", "Overhead")}
        self.world_tile = tk.StringVar(value="Plains")
        self.world_editing = False
        self.world_paint_anchor = None
        self.map_data = self._blank_map()
        self.map_path = Path(__file__).resolve().parent / "dbuj3_ascii_branch_data" / "maps"
        self.map_path.mkdir(parents=True, exist_ok=True)
        self.procedural_config_path = Path(__file__).resolve().parent / "dbuj3_ascii_branch_data" / "procedural_tiles.json"
        self.generated_map_path = self.map_path / "_generated"
        self.generated_map_path.mkdir(parents=True, exist_ok=True)
        self.procedural_config = self._load_procedural_config()
        self.local_origin = self.FIXED_LOCATIONS["West Capitol"][:2]
        self._map_return_stack = []
        # Nearby generated regions are prepared off the Tkinter thread. Only the
        # main thread installs map data into the canvas.
        self._region_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="dbuj3-map")
        self._region_cache = {}
        self._region_futures = {}
        self._region_poll_id = None
        self._pending_region_transition = None
        self._pending_local_entry = None
        self._viewport_tile_items = {}
        self._viewport_entity_items = {}
        self._viewport_marker_items = []
        self._viewport_region_size = None
        self._viewport_bounds = None
        # Environment simulation state is kept in map data so saved and generated
        # areas share the same elevation, hydrology and weather rules.
        self.player_elevation = 0
        self.player_depth = 0
        self.flight_test_enabled = False
        self.weather_state = {"type":"clear", "intensity":0.0, "seed":self.world_seed}
        self._environment_frame = 0
        self._environment_ticks = 0
        self._environment_after_id = None
        self._rain_items = []
        self._rain_canvas = None
        self._rain_particle_type = None
        self._haze_signature = None
        # Lightweight diagnostics: timings are collected only around existing
        # movement/redraw work; F3 shows the overlay and F4 resets the samples.
        self._perf_enabled = False
        self._perf_samples = {"move": [], "redraw": [], "heartbeat": [], "viewport": []}
        self._perf_last_heartbeat = time.perf_counter()
        self._perf_heartbeat_id = None
        self._perf_overlay_item = None
        self._build_ui()
        self._performance_heartbeat()
        self.win.bind("<Destroy>", self._shutdown_region_workers, add="+")
        self._draw_planet_map()
        self._animate_environment()

    def _load_world_seed(self):
        # Each character/save gets a persistent seed; fixed landmarks stay at shared coordinates.
        base = Path(__file__).resolve().parent / "dbuj3_ascii_branch_data" / "world_seeds"
        base.mkdir(parents=True, exist_ok=True)
        try:
            character = self.app.char() if callable(getattr(self.app, "char", None)) else {}
            identity = str(character.get("id") or character.get("character_id") or character.get("name") or self.app.state.get("player_uid", "default"))
            key = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
            seed_path = base / (key + ".json")
            if seed_path.exists():
                return int(json.loads(seed_path.read_text(encoding="utf-8"))["seed"])
            seed = random.SystemRandom().randint(1, 2**31 - 1)
            seed_path.write_text(json.dumps({"seed": seed, "character_key": key}, indent=2), encoding="utf-8")
            return seed
        except Exception:
            return 20261129

    def _generate_world(self, seed):
        rng = random.Random(seed)
        # Irregular polygon coastlines traced to the supplied DBZ Earth reference.
        # The central continent is deliberately elongated east-west, with a western
        # peninsula, detached north-west landmass, and southern/eastern island chains.
        land_polygons = [
            [(13,27),(18,23),(24,24),(29,20),(37,22),(43,19),(50,20),(54,14),(60,8),(67,7),(73,10),(79,7),(85,10),(91,7),(99,8),(104,6),(112,9),(118,15),(119,22),(115,28),(111,32),(113,39),(111,46),(114,52),(109,57),(103,60),(98,58),(95,64),(90,68),(84,66),(79,69),(74,67),(70,72),(64,69),(59,72),(54,68),(49,69),(45,64),(40,65),(36,60),(32,58),(29,52),(24,50),(20,46),(15,44),(11,39),(9,33)],
            [(8,7),(12,5),(17,7),(21,5),(26,6),(31,5),(35,8),(34,14),(31,18),(25,21),(19,21),(14,19),(9,16),(7,11)],
            [(3,43),(8,39),(14,40),(18,45),(20,51),(17,57),(21,62),(28,66),(32,73),(35,81),(32,91),(27,96),(22,92),(19,86),(14,81),(10,76),(7,68),(4,60),(2,52)],
            [(47,77),(50,74),(54,75),(56,79),(54,84),(50,86),(46,83)],
            [(58,74),(63,73),(67,76),(67,82),(63,85),(59,82),(56,78)],
            [(67,86),(71,84),(75,86),(77,91),(73,96),(69,94)],
            [(78,78),(83,76),(87,78),(89,82),(85,85),(80,84)],
            [(92,68),(96,67),(100,70),(102,75),(99,79),(95,77),(92,73)],
            [(104,62),(108,60),(112,63),(114,68),(111,72),(106,69)],
            [(117,68),(121,67),(123,70),(123,75),(120,77),(117,73)],
        ]
        def inside_polygon(x, y, poly):
            hit = False
            j = len(poly) - 1
            for i, (xi, yi) in enumerate(poly):
                xj, yj = poly[j]
                if ((yi > y) != (yj > y)) and (x < (xj-xi)*(y-yi)/(yj-yi+1e-12)+xi):
                    hit = not hit
                j = i
            return hit
        rows=[]
        for y in range(self.WORLD_H):
            row=[]
            for x in range(self.WORLD_W):
                land = any(inside_polygon(x, y, poly) for poly in land_polygons)
                # A tiny fixed buffer around named sites keeps their map markers on land.
                if any((x-lx)**2 + (y-ly)**2 <= 2 for lx,ly,_kind in self.FIXED_LOCATIONS.values()):
                    land = True
                if not land:
                    ch = "~" if rng.random() < .88 else "≈"
                else:
                    n = rng.random()
                    # Northern mountain belts, western highlands, southern desert and plains.
                    if (y < 23 and n < .34) or (x < 22 and 43 < y < 70 and n < .30): ch = "^"
                    elif (x > 55 and y < 34 and n < .10): ch = "^"
                    elif n < .24: ch = '"'
                    elif n < .31: ch = ":"
                    elif n < .34: ch = "~"
                    else: ch = "."
                row.append(ch)
            rows.append(row)
        for name,(x,y,kind) in self.FIXED_LOCATIONS.items():
            if 0 <= y < self.WORLD_H and 0 <= x < self.WORLD_W:
                rows[y][x] = "@" if kind == "city" else "*"
        return rows

    def _blank_map(self, name="Untitled Map", map_id="untitled_map"):
        """Create a neutral grass map; never silently substitute a West City preset."""
        w, h = self.MAP_W, self.MAP_H
        tiles = [["grass" for _ in range(w)] for _ in range(h)]
        spawn = {"x": w // 2, "y": h // 2}
        return {
            "name": name, "map_id": map_id, "planet": "Earth",
            "width": w, "height": h, "tiles": tiles, "entities": [],
            "spawn": dict(spawn), "spawn_points": {"default": dict(spawn)},
            "elevation": [[0 for _ in range(w)] for _ in range(h)],
            "water_depth": [[0 for _ in range(w)] for _ in range(h)],
            "water_floor": [[None for _ in range(w)] for _ in range(h)],
            "weather": {"type":"clear", "intensity":0.0},
        }

    def _build_ui(self):
        top=ttk.Frame(self.win,padding=8); top.pack(fill=tk.X)
        ttk.Label(top,text="ASCII WORLD — EXPERIMENTAL",font=("Segoe UI",15,"bold"),foreground="#fbbf24").pack(side=tk.LEFT,padx=(0,14))
        ttk.Button(top,text="Earth World Map",command=self.show_planet).pack(side=tk.LEFT,padx=3)
        ttk.Button(top,text="Edit World Map",command=self.show_world_editor).pack(side=tk.LEFT,padx=3)
        ttk.Button(top,text="Enter / Local Map",command=self.enter_local).pack(side=tk.LEFT,padx=3)
        ttk.Button(top,text="Map Maker",command=self.show_editor).pack(side=tk.LEFT,padx=3)
        ttk.Label(top,text="Arrow keys: move  Enter: enter region  Esc: world map",foreground="#93c5fd").pack(side=tk.RIGHT)
        body=ttk.Frame(self.win,padding=8); body.pack(fill=tk.BOTH,expand=True)
        map_frame=ttk.Frame(body); map_frame.pack(side=tk.LEFT,fill=tk.BOTH,expand=True)
        self.canvas=tk.Canvas(map_frame,bg="#090d16",highlightthickness=1,highlightbackground="#334155",width=990,height=650)
        hbar=ttk.Scrollbar(map_frame,orient=tk.HORIZONTAL,command=self.canvas.xview)
        vbar=ttk.Scrollbar(map_frame,orient=tk.VERTICAL,command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=hbar.set,yscrollcommand=vbar.set)
        self.canvas.grid(row=0,column=0,sticky="nsew"); vbar.grid(row=0,column=1,sticky="ns"); hbar.grid(row=1,column=0,sticky="ew")
        map_frame.rowconfigure(0,weight=1); map_frame.columnconfigure(0,weight=1)
        # Scrollable tool sidebar: keep every Map Maker control reachable on
        # shorter displays and at higher Windows display-scaling settings.
        side_outer=ttk.Frame(body,width=265); side_outer.pack(side=tk.RIGHT,fill=tk.Y)
        side_outer.pack_propagate(False)
        side_canvas=tk.Canvas(side_outer,highlightthickness=0,width=245,bg="#0b0f19",bd=0)
        side_scroll=ttk.Scrollbar(side_outer,orient=tk.VERTICAL,command=side_canvas.yview)
        side_canvas.configure(yscrollcommand=side_scroll.set)
        side_scroll.pack(side=tk.RIGHT,fill=tk.Y)
        side_canvas.pack(side=tk.LEFT,fill=tk.BOTH,expand=True)
        side=ttk.Frame(side_canvas,padding=10)
        side_window=side_canvas.create_window((0,0),window=side,anchor="nw")
        def _sync_side_scroll(_event=None):
            # Let the embedded frame keep its natural requested height. Forcing
            # its height to the viewport height can stretch/clip packed controls
            # on Windows; the canvas bbox is the authoritative scroll region.
            side_canvas.update_idletasks()
            content_width=max(1,side_canvas.winfo_width())
            side_canvas.itemconfigure(side_window,width=content_width)
            bbox=side_canvas.bbox(side_window)
            if bbox:
                side_canvas.configure(scrollregion=(0,0,content_width,max(bbox[3],side.winfo_reqheight())))
        side.bind("<Configure>",lambda _e: side_canvas.after_idle(_sync_side_scroll),add="+")
        side_canvas.bind("<Configure>",lambda _e: side_canvas.after_idle(_sync_side_scroll),add="+")
        def _side_mousewheel(event):
            if getattr(event,"delta",0):
                side_canvas.yview_scroll(int(-event.delta/120),"units")
            elif getattr(event,"num",None)==4:
                side_canvas.yview_scroll(-3,"units")
            elif getattr(event,"num",None)==5:
                side_canvas.yview_scroll(3,"units")
        side_canvas.bind("<MouseWheel>",_side_mousewheel)
        side_canvas.bind("<Button-4>",_side_mousewheel)
        side_canvas.bind("<Button-5>",_side_mousewheel)
        ttk.Label(side,text="WORLD / TILE INFO",font=("Segoe UI",10,"bold"),foreground="#fbbf24").pack(anchor=tk.W)
        self.info=tk.Text(side,height=7,width=30,bg="#111827",fg="#e2e8f0",wrap=tk.WORD,font=("Consolas",9),state=tk.DISABLED); self.info.pack(fill=tk.X,pady=6)
        ttk.Label(side,text="MAP MAKER TOOLS",font=("Segoe UI",10,"bold"),foreground="#fbbf24").pack(anchor=tk.W,pady=(8,3))
        ttk.Label(side,text="Editing tool:").pack(anchor=tk.W)
        self.editor_tool_cb=ttk.Combobox(side,state="readonly",textvariable=self.editor_tool,values=["Paint","Bucket Fill","Eyedropper","Select / Copy","Paste","Move Entity","Duplicate Entity","Rotate Entity","Delete Entity","Set Spawn","Place NPC","Elevation","Water Depth","Water Floor"],height=12)
        self.editor_tool_cb.pack(fill=tk.X,pady=3)
        self.editor_tool_cb.bind("<<ComboboxSelected>>",lambda _e:self._tool_changed())
        ttk.Label(side,text="Search tile catalog:").pack(anchor=tk.W,pady=(5,0))
        ttk.Entry(side,textvariable=self.tile_search).pack(fill=tk.X,pady=2)
        self.tile_search.trace_add("write",lambda *_:self._refresh_tile_catalog())
        ttk.Button(side,text="★ Favorite Selected Tile",command=self._favorite_selected_tile).pack(fill=tk.X,pady=2)
        ttk.Button(side,text="Show Favorites / Recent",command=self._show_favorite_tiles).pack(fill=tk.X,pady=2)
        ttk.Label(side,text="Tile catalog:").pack(anchor=tk.W)
        self.tool_cb=ttk.Combobox(side,state="readonly",textvariable=self.selected_tool,values=list(self.TILE_INFO.keys()),height=18); self.tool_cb.pack(fill=tk.X,pady=3)
        ttk.Label(side,text="Brush size:").pack(anchor=tk.W,pady=(5,0))
        ttk.Combobox(side,state="readonly",textvariable=self.brush_size,values=[1,3,5],height=3).pack(fill=tk.X,pady=2)
        ttk.Label(side,text="Paint shape:").pack(anchor=tk.W,pady=(5,0))
        self.paint_shape_cb=ttk.Combobox(side,state="readonly",textvariable=self.paint_shape,values=["Brush","Straight Line","Square","Rectangle","Circle"])
        self.paint_shape_cb.current(0)
        self.paint_shape_cb.pack(fill=tk.X,pady=3)
        ttk.Label(side,text="Drag on the map to paint the selected shape.",wraplength=220,foreground="#94a3b8").pack(anchor=tk.W,pady=(0,4))
        ttk.Label(side,text="Entity type:").pack(anchor=tk.W,pady=(5,0))
        self.entity_type_cb=ttk.Combobox(side,state="readonly",textvariable=self.entity_type,values=["npc","object","interaction"]); self.entity_type_cb.pack(fill=tk.X,pady=3)
        ttk.Label(side,text="NPC:").pack(anchor=tk.W,pady=(4,0))
        npc_names=sorted(NPCS_DB.keys())[:500]
        self.npc_cb=ttk.Combobox(side,state="normal",textvariable=self.selected_npc,values=npc_names); self.npc_cb.pack(fill=tk.X,pady=3)
        ttk.Label(side,text="Object / interaction name:").pack(anchor=tk.W,pady=(4,0))
        ttk.Entry(side,textvariable=self.object_name).pack(fill=tk.X,pady=3)
        ttk.Button(side,text="Place / Configure Entity",command=self.arm_entity_placement).pack(fill=tk.X,pady=3)
        ttk.Button(side,text="Delete Entity (Click on Map)",command=lambda:self.arm_placement("delete_entity")).pack(fill=tk.X,pady=3)
        ttk.Button(side,text="Set Player Spawn Here",command=lambda:self.arm_placement("spawn")).pack(fill=tk.X,pady=3)
        ttk.Button(side,text="Undo",command=self.undo).pack(fill=tk.X,pady=2)
        ttk.Button(side,text="Redo",command=self.redo).pack(fill=tk.X,pady=2)
        zoomrow=ttk.Frame(side); zoomrow.pack(fill=tk.X,pady=2)
        ttk.Button(zoomrow,text="− Zoom",command=lambda:self._change_zoom(-0.2)).pack(side=tk.LEFT,fill=tk.X,expand=True)
        ttk.Button(zoomrow,text="+ Zoom",command=lambda:self._change_zoom(0.2)).pack(side=tk.LEFT,fill=tk.X,expand=True)
        ttk.Button(side,text="Grid Lines",command=self._toggle_grid_options).pack(fill=tk.X,pady=2)
        ttk.Button(side,text="Layer Visibility",command=self._layer_options).pack(fill=tk.X,pady=2)
        ttk.Button(side,text="Procedural Tile Editor",command=self.open_procedural_tile_editor).pack(fill=tk.X,pady=3)
        ttk.Label(side,text="Active paint layer:").pack(anchor=tk.W,pady=(4,0))
        self.layer_cb=ttk.Combobox(side,state="readonly",textvariable=self.active_layer,values=["Ground","Ground Details","Structures","Objects","Entities","Overhead"])
        self.layer_cb.pack(fill=tk.X,pady=2)
        ttk.Button(side,text="Clear Active Layer",command=self.clear_active_layer).pack(fill=tk.X,pady=2)
        ttk.Label(side,text="World Map terrain:").pack(anchor=tk.W,pady=(7,0))
        self.world_tile_cb=ttk.Combobox(side,state="readonly",textvariable=self.world_tile,values=["Ocean","Deep Ocean","Plains","Forest","Desert","Mountains","City","Landmark"])
        self.world_tile_cb.pack(fill=tk.X,pady=2)
        ttk.Button(side,text="Save World Map",command=self.save_world_map).pack(fill=tk.X,pady=2)
        ttk.Button(side,text="Map Minimap",command=self._open_minimap).pack(fill=tk.X,pady=2)
        ttk.Button(side,text="Map Connection Inspector",command=self._connection_inspector).pack(fill=tk.X,pady=2)
        ttk.Button(side,text="Playtest Map",command=self._toggle_playtest).pack(fill=tk.X,pady=2)
        ttk.Button(side,text="Door Connections",command=self.open_door_connections).pack(fill=tk.X,pady=3)
        ttk.Separator(side,orient=tk.HORIZONTAL).pack(fill=tk.X,pady=7)
        ttk.Label(side,text="INTERIOR MAPS",font=("Segoe UI",9,"bold"),foreground="#67e8f9").pack(anchor=tk.W,pady=(2,3))
        ttk.Button(side,text="Create Interior Map",command=self.create_interior_map).pack(fill=tk.X,pady=3)
        ttk.Button(side,text="Open Interior Map",command=self.open_interior_map).pack(fill=tk.X,pady=3)
        ttk.Button(side,text="Resize Map",command=self.resize_map).pack(fill=tk.X,pady=3)
        ttk.Button(side,text="Rename Map",command=self.rename_map).pack(fill=tk.X,pady=3)
        ttk.Button(side,text="Duplicate Map",command=self.duplicate_map).pack(fill=tk.X,pady=3)
        ttk.Button(side,text="Clear Map (All Grass)",command=self.clear_local_map).pack(fill=tk.X,pady=3)
        ttk.Button(side,text="Save Map Template",command=self.save_map).pack(fill=tk.X,pady=(8,3))
        ttk.Separator(side,orient=tk.HORIZONTAL).pack(fill=tk.X,pady=6)
        ttk.Label(side,text="TERRAIN / ENVIRONMENT",foreground="#7dd3fc").pack(anchor=tk.W)
        ttk.Button(side,text="Elevation Painter",command=self.open_elevation_tool).pack(fill=tk.X,pady=2)
        ttk.Button(side,text="Water Depth Painter",command=self.open_water_depth_tool).pack(fill=tk.X,pady=2)
        ttk.Button(side,text="Underwater Floor Painter",command=self.open_water_floor_tool).pack(fill=tk.X,pady=2)
        ttk.Button(side,text="Weather Settings",command=self.open_weather_editor).pack(fill=tk.X,pady=2)
        ttk.Button(side,text="City Generation Rules",command=self.open_city_rules_editor).pack(fill=tk.X,pady=2)
        ttk.Button(side,text="Save Current Map as Building",command=self.save_building_prefab).pack(fill=tk.X,pady=2)
        self.flight_test_var=tk.BooleanVar(value=False)
        ttk.Checkbutton(side,text="Flight Test Mode",variable=self.flight_test_var,command=self.toggle_flight_test).pack(anchor=tk.W,pady=3)
        ttk.Label(side,text="Local flight: PageUp / PageDown\nWorld flight: ignores terrain barriers",foreground="#93c5fd",wraplength=220).pack(anchor=tk.W)
        ttk.Button(side,text="Load Map Template",command=self.load_map).pack(fill=tk.X,pady=3)
        ttk.Button(side,text="Edit Selected Entity",command=self.edit_selected_entity).pack(fill=tk.X,pady=3)
        self.help_lbl=ttk.Label(side,text="Editor: select a tile and drag to paint with Brush, Straight Line, Square, Rectangle, or Circle. Choose Place Entity or Spawn for objects. Use Delete Entity (Click on Map) or right-click to remove entities.",wraplength=220,foreground="#94a3b8"); self.help_lbl.pack(anchor=tk.W,pady=(10,4))
        # Refresh once after every sidebar control has been created. Bind the
        # wheel on the sidebar and descendants so scrolling works over controls.
        def _side_wheel(event):
            if getattr(event,"delta",0):
                side_canvas.yview_scroll(-1 if event.delta>0 else 1,"units")
            elif getattr(event,"num",None)==4:
                side_canvas.yview_scroll(-3,"units")
            elif getattr(event,"num",None)==5:
                side_canvas.yview_scroll(3,"units")
            return "break"
        def _bind_side_wheel(widget):
            widget.bind("<MouseWheel>",_side_wheel,add="+")
            widget.bind("<Button-4>",_side_wheel,add="+")
            widget.bind("<Button-5>",_side_wheel,add="+")
            for child in widget.winfo_children():
                _bind_side_wheel(child)
        _bind_side_wheel(side)
        side_canvas.after_idle(_sync_side_scroll)
        ttk.Label(self.win,textvariable=self.status,anchor=tk.W,relief=tk.SUNKEN,padding=5).pack(fill=tk.X,side=tk.BOTTOM)
        ttk.Label(self.win,textvariable=self.coordinate_status,anchor=tk.W,relief=tk.SUNKEN,padding=(8,4),foreground="#38bdf8").pack(fill=tk.X,side=tk.BOTTOM)
        self.canvas.bind("<Motion>",self._update_coordinate_status)
        self.canvas.bind("<Leave>",lambda _e:self.coordinate_status.set("Tile: —, —"))
        self.canvas.bind("<Button-1>",self._left_click)
        self.canvas.bind("<B1-Motion>",self._paint_drag_motion)
        self.canvas.bind("<ButtonRelease-1>",self._paint_drag_release)
        self.canvas.bind("<Button-3>",self._right_click)
        self.canvas.bind("<ButtonPress-2>",lambda e:self.canvas.scan_mark(e.x,e.y))
        self.canvas.bind("<B2-Motion>",lambda e:self.canvas.scan_dragto(e.x,e.y,gain=1))
        self.canvas.bind("<Configure>",lambda e:self._redraw())
        self._held_move_direction = None
        self._move_repeat_id = None
        self.win.bind("<Up>",lambda e:self._on_move_key_press(0,-1))
        self.win.bind("<Down>",lambda e:self._on_move_key_press(0,1))
        self.win.bind("<Left>",lambda e:self._on_move_key_press(-1,0))
        self.win.bind("<Right>",lambda e:self._on_move_key_press(1,0))
        self.win.bind("<KeyRelease-Up>",lambda e:self._on_move_key_release(0,-1))
        self.win.bind("<KeyRelease-Down>",lambda e:self._on_move_key_release(0,1))
        self.win.bind("<KeyRelease-Left>",lambda e:self._on_move_key_release(-1,0))
        self.win.bind("<KeyRelease-Right>",lambda e:self._on_move_key_release(1,0))
        self.win.bind("<KeyPress-Prior>",lambda e:self._change_vertical_level(1))
        self.win.bind("<KeyPress-Next>",lambda e:self._change_vertical_level(-1))
        self.win.bind("<F3>",lambda e:self._toggle_performance_overlay())
        self.win.bind("<F4>",lambda e:self._reset_performance_samples())
        self.win.bind("<FocusOut>",lambda e:self._stop_held_movement(),add="+")
        self.win.bind("<Return>",lambda e:self.enter_local()); self.win.bind("<Escape>",lambda e:self._escape_editor())
        self._planet_button=None

    def _is_elevation_transition_allowed(self, current_tile, current_elevation, target_tile, target_elevation,
                                         current_xy=None, target_xy=None, map_data=None):
        """Allow height changes only across an explicitly generated ramp edge.

        Ramp permissions belong to one adjacent tile pair, not to every tile
        touching a ramp glyph. This prevents a player from stepping off a
        plateau on any side of a ramp.
        """
        if int(target_elevation) == int(current_elevation):
            return True
        if current_xy is None or target_xy is None or map_data is None:
            return False
        a = tuple(current_xy); b = tuple(target_xy)
        edge = (a, b) if a <= b else (b, a)
        # The index holds tuples, so list-form (JSON) edges match too.
        return edge[1] in self._ramp_index(map_data).get(edge[0], ())

    def _can_enter_local_tile(self, current_xy, target_xy, map_data=None, flight=None):
        """Fast O(1) movement gate; map layers are normalized when maps load."""
        data = map_data if map_data is not None else self.map_data
        flight = self.flight_test_enabled if flight is None else bool(flight)
        cx, cy = current_xy
        tx, ty = target_xy
        if not (0 <= tx < data["width"] and 0 <= ty < data["height"]):
            return False, "That is outside the area."
        target_tile = data["tiles"][ty][tx]
        if flight:
            return True, ""
        water_tiles = ("water", "deep_water", "water_river", "water_lake", "water_pond", "waterfall")
        if (target_tile in self.BLOCKED_TILES and target_tile not in water_tiles) or target_tile in ("cliff_face", "cliff_edge", "cave_wall", "cave_stalagmite", "cave_crystal"):
            return False, "Blocked — impassable terrain."
        current_tile = data["tiles"][cy][cx]
        elevation = data.get("elevation")
        current_elevation = int(elevation[cy][cx]) if elevation else 0
        target_elevation = int(elevation[ty][tx]) if elevation else 0
        if not self._is_elevation_transition_allowed(current_tile, current_elevation, target_tile, target_elevation,
                                                    current_xy, target_xy, data):
            return False, "The elevation change is too steep. Find a slope, ramp, or stairs."
        return True, ""

    def _toggle_performance_overlay(self):
        self._perf_enabled = not self._perf_enabled
        if not self._perf_enabled:
            if self._perf_overlay_item is not None:
                try: self.canvas.delete(self._perf_overlay_item)
                except tk.TclError: pass
                self._perf_overlay_item = None
        else:
            self._update_performance_overlay()
        self.status.set("Performance overlay ON (F3) — F4 resets samples." if self._perf_enabled else "Performance overlay OFF.")
        return "break"

    def _reset_performance_samples(self):
        for values in self._perf_samples.values():
            values.clear()
        self._perf_last_heartbeat = time.perf_counter()
        if self._perf_enabled:
            self._update_performance_overlay()
        self.status.set("Performance benchmark samples reset.")
        return "break"

    def _record_performance_sample(self, name, elapsed_ms):
        values = self._perf_samples.setdefault(name, [])
        values.append(float(elapsed_ms))
        if len(values) > 120:
            del values[:-120]

    def _update_performance_overlay(self):
        if not self._perf_enabled or not hasattr(self, "canvas"):
            return
        def stats(name):
            values = self._perf_samples.get(name, [])
            if not values: return "—"
            return f"{sum(values)/len(values):.1f} avg / {max(values):.1f} max"
        heartbeat = self._perf_samples.get("heartbeat", [])
        rate = (1000.0 / (sum(heartbeat)/len(heartbeat))) if heartbeat else 0.0
        try:
            items = len(self.canvas.find_all())
            x = self.canvas.canvasx(max(20, self.canvas.winfo_width()-12))
            y = self.canvas.canvasy(10)
            message = (f"PERF  |  UI heartbeat: {rate:.1f} Hz\n"
                       f"Move ms: {stats('move')}\n"
                       f"Redraw ms: {stats('redraw')}\n"
                       f"Viewport ms: {stats('viewport')}\n"
                       f"Canvas items: {items}  |  Zoom: {self._zoom:.2f}x")
            if self._perf_overlay_item is None or not self.canvas.type(self._perf_overlay_item):
                self._perf_overlay_item = self.canvas.create_text(x, y, anchor="ne", text=message,
                    fill="#f8fafc", font=("Consolas", 9, "bold"), justify=tk.RIGHT,
                    tags=("performance_overlay",))
            else:
                self.canvas.coords(self._perf_overlay_item, x, y)
                self.canvas.itemconfigure(self._perf_overlay_item, text=message)
            self.canvas.tag_raise(self._perf_overlay_item)
        except (tk.TclError, AttributeError):
            self._perf_overlay_item = None

    def _performance_heartbeat(self):
        if not self.win.winfo_exists():
            return
        now = time.perf_counter()
        self._record_performance_sample("heartbeat", (now-self._perf_last_heartbeat)*1000.0)
        self._perf_last_heartbeat = now
        if self._perf_enabled:
            self._update_performance_overlay()
        self._perf_heartbeat_id = self.win.after(100, self._performance_heartbeat)

    def _set_info(self,text):
        self.info.configure(state=tk.NORMAL); self.info.delete("1.0",tk.END); self.info.insert("1.0",text); self.info.configure(state=tk.DISABLED)

    WORLD_TILE_CODES = {"Ocean":"~", "Deep Ocean":"≈", "Plains":".", "Forest":'"', "Desert":":", "Mountains":"^", "City":"@", "Landmark":"*"}
    WORLD_TILE_COLORS = {"~":"#38bdf8", "≈":"#0284c7", ".":"#86a789", '"':"#4ade80", ":":"#e7c98a", "^":"#cbd5e1", "@":"#fbbf24", "*":"#f0abfc"}

    def show_world_editor(self):
        self.view="planet"; self.mode="editor"; self.world_editing=True
        self.status.set("WORLD MAP MAKER — paint Earth terrain using the World Map terrain catalog. Save World Map to persist changes.")
        self._draw_planet_map(); self.canvas.focus_set()

    def save_world_map(self):
        try:
            self.world_map_path.parent.mkdir(parents=True,exist_ok=True)
            payload={"format_version":1,"map_type":"earth_world","width":self.WORLD_W,"height":self.WORLD_H,"tiles":self.world}
            temp=self.world_map_path.with_suffix(".json.tmp")
            temp.write_text(json.dumps(payload,indent=2),encoding="utf-8")
            temp.replace(self.world_map_path)
            self.status.set("Earth World Map saved independently of local maps and interiors.")
        except Exception as exc:
            messagebox.showerror("World Map Save Failed",str(exc),parent=self.win)

    def _world_paint(self,x,y):
        if not (0<=x<self.WORLD_W and 0<=y<self.WORLD_H): return
        code=self.WORLD_TILE_CODES.get(self.world_tile.get(),".")
        self.world[y][x]=code
        tag=f"world_cell_{x}_{y}"
        self.canvas.delete(tag)
        col=self.WORLD_TILE_COLORS.get(code,"#86a789")
        self.canvas.create_text(12+x*8,32+y*11,anchor="nw",text=code,fill=col,font=("Consolas",9,"normal"),tags=("world_map_cell",tag))
        self.canvas.tag_lower(tag)
        self.status.set(f"World Map: painting {self.world_tile.get()} at ({x}, {y}). Save World Map to keep the change.")

    def show_planet(self):
        self.view="planet"; self.mode="play"; self.world_editing=False; self.status.set("Earth World Map — arrow keys move across the planet; Enter enters a region."); self._draw_planet_map(); self.canvas.focus_set()

    def _draw_planet_map(self):
        self.canvas.delete("all")
        title="EARTH — WORLD MAP MAKER" if self.mode=="editor" else "EARTH — WORLD MAP  |  @ CITY  * LANDMARK  ^ MOUNTAIN  \" FOREST  : DESERT  ~ OCEAN  . PLAINS"
        self.canvas.create_text(12,8,anchor="nw",text=title,fill="#fbbf24",font=("Consolas",11,"bold"))
        ox,oy=12,32; cw,ch=8,11
        for y,row in enumerate(self.world):
            for x,chv in enumerate(row):
                col=self.WORLD_TILE_COLORS.get(chv,"#86a789")
                self.canvas.create_text(ox+x*cw,oy+y*ch,anchor="nw",text=chv,fill=col,font=("Consolas",9,"bold" if chv in "@*" else "normal"),tags=("world_map_cell",f"world_cell_{x}_{y}"))
        if self.mode=="play":
            px,py=self.player
            self.canvas.create_text(ox+px*cw,oy+py*ch,anchor="nw",text="X",fill="#ffffff",font=("Consolas",10,"bold"),tags=("world_player_marker",f"world_cell_{px}_{py}"))
        self.canvas.configure(scrollregion=(0,0,ox+self.WORLD_W*cw+20,oy+self.WORLD_H*ch+20))
        self._set_info(("WORLD MAP EDITOR\nChoose a World Map terrain type, then click/drag to paint.\n" if self.mode=="editor" else "") + self._world_location_info())

    def _world_cell_click(self,event):
        if self.view!="planet":
            return "break"
        current=self.canvas.find_withtag("current")
        if current:
            tags=self.canvas.gettags(current[0])
            for tag in tags:
                if tag.startswith("world_cell_"):
                    try:
                        x,y=tag[len("world_cell_"):].split("_",1)
                        self.player=[int(x),int(y)]
                        biome=self._world_biome_at(int(x),int(y))
                        self._draw_planet_map()
                        self.coordinate_status.set(f"World Tile: {x}, {y}  |  Biome: {biome}")
                        self.status.set(f"World coordinates {x}, {y} — {biome}. Press Enter to enter this region.")
                    except (ValueError,TypeError):
                        pass
                    return "break"
        # Fallback coordinate hit-test for clicks on the map's whitespace.
        return self._select_world_from_event(event)

    def _world_cell_at(self,event):
        ox,oy,cw,ch=12,32,8,11
        x=int((self.canvas.canvasx(event.x)-ox)//cw); y=int((self.canvas.canvasy(event.y)-oy)//ch)
        return (x,y) if 0<=x<self.WORLD_W and 0<=y<self.WORLD_H else None

    def _select_world_from_event(self,event):
        ox,oy,cw,ch=12,32,8,11
        x=int((self.canvas.canvasx(event.x)-ox)//cw)
        y=int((self.canvas.canvasy(event.y)-oy)//ch)
        if 0<=x<self.WORLD_W and 0<=y<self.WORLD_H:
            self.player=[x,y]
            biome=self._world_biome_at(x,y)
            self._draw_planet_map()
            self.coordinate_status.set(f"World Tile: {x}, {y}  |  Biome: {biome}")
            self.status.set(f"World coordinates {x}, {y} — {biome}. Press Enter to enter this region.")
        return "break"

    def _world_biome_at(self, x, y):
        """Translate the selected World Map terrain code into its biome label."""
        if not (0 <= x < self.WORLD_W and 0 <= y < self.WORLD_H):
            return "Unknown"
        code = self.world[y][x]
        return {"~":"Ocean", "≈":"Ocean", ".":"Plains", '"':"Forest", ":":"Desert", "^":"Mountains", "@":"City", "*":"Landmark"}.get(code, "Unknown")

    def _world_location_info(self):
        x,y=self.player
        loc=next((n for n,p in self.FIXED_LOCATIONS.items() if p[:2]==(x,y)),None)
        biome=self._world_biome_at(x,y)
        return f"Planet: Earth\nWorld seed: {self.world_seed}\nCoordinates: {x}, {y}\nBiome: {biome}\n\n{loc or 'Uncharted region'}\n\nMove with arrow keys. Press Enter to generate / enter a local map. Fixed Dragon Ball locations retain their positions; wilderness terrain is seed-generated."

    def _update_local_player_marker(self):
        """Move reusable player glyph items; terrain is never rebuilt for a step."""
        if self.view != "local" or self.mode != "play":
            return
        if self.map_data.get("generated") and not self.map_data.get("fixed_area_placeholder"):
            gx = self.map_data["width"] + self.player[0]
            gy = self.map_data["height"] + self.player[1]
        else:
            gx, gy = self.player
        px, py = 12 + gx * self.TILE_W, 34 + gy * self.TILE_H
        if len(self._viewport_marker_items) != 7 or not self._viewport_marker_items or not all(self.canvas.type(i) for i in self._viewport_marker_items):
            self._viewport_marker_items = []
            font_size = max(9, int(12 * self._zoom))
            for dx, dy in ((-1,0),(1,0),(0,-1),(0,1),(-1,-1),(1,1)):
                self._viewport_marker_items.append(self.canvas.create_text(px+dx, py+dy, anchor="nw", text="@", fill="#111827", font=("Consolas", font_size+1, "bold"), tags=("local_player_marker",)))
            self._viewport_marker_items.append(self.canvas.create_text(px, py, anchor="nw", text="@", fill="#ffffff", font=("Consolas", font_size, "bold"), tags=("local_player_marker",)))
        else:
            for item, (dx,dy) in zip(self._viewport_marker_items[:6], ((-1,0),(1,0),(0,-1),(0,1),(-1,-1),(1,1))):
                self.canvas.coords(item, px+dx, py+dy)
            self.canvas.coords(self._viewport_marker_items[6], px, py)
        self._center_local_camera()
        if self.map_data.get("generated") and not self.map_data.get("fixed_area_placeholder"):
            self._ensure_local_viewport_tiles()

    def _update_world_player_marker(self):
        """Move only the world-map player marker; terrain remains untouched."""
        if self.view != "planet" or self.mode != "play":
            return
        self.canvas.delete("world_player_marker")
        x, y = self.player
        ox, oy, cw, ch = 12, 32, 8, 11
        self.canvas.create_text(ox+x*cw, oy+y*ch, anchor="nw", text="X", fill="#ffffff",
                                font=("Consolas",10,"bold"), tags=("world_player_marker",f"world_cell_{x}_{y}"))
        self._set_info(self._world_location_info())
        self.coordinate_status.set(f"World Tile: {x}, {y}  |  Biome: {self._world_biome_at(x,y)}")

    def _on_move_key_press(self, dx, dy):
        """Start immediate movement and a predictable repeat independent of OS key delay."""
        direction=(dx,dy)
        if self.mode!="play" or self.view not in ("local","planet"):
            return "break"
        if self._held_move_direction != direction:
            self._stop_held_movement()
            self._held_move_direction=direction
            self._move(dx,dy)
            self._move_repeat_id=self.win.after(145,self._repeat_held_movement)
        return "break"

    def _repeat_held_movement(self):
        self._move_repeat_id=None
        direction=self._held_move_direction
        if direction is None or self.mode!="play" or self.view not in ("local","planet"):
            return
        self._move(*direction)
        try: self._move_repeat_id=self.win.after(92,self._repeat_held_movement)
        except tk.TclError: self._move_repeat_id=None

    def _on_move_key_release(self, dx, dy):
        if self._held_move_direction==(dx,dy):
            self._stop_held_movement()
        return "break"

    def _stop_held_movement(self):
        self._held_move_direction=None
        if self._move_repeat_id is not None:
            try: self.win.after_cancel(self._move_repeat_id)
            except (tk.TclError,AttributeError): pass
            self._move_repeat_id=None

    def _change_vertical_level(self,delta):
        if self.view!="local": return
        x,y=self.player
        tile=self.map_data["tiles"][y][x]
        in_water=tile in self.WATER_SURFACE_TILES
        diving=in_water and (self.player_depth>0 or (delta<0 and int(self.player_elevation)<=int(self.map_data["elevation"][y][x])))
        if self.flight_test_enabled and not diving:
            self.player_elevation=max(-self.MAX_DEPTH,min(50,int(self.player_elevation)+int(delta)))
            self._force_elevation_redraw=True
            self.status.set(f"Flight test altitude: {self.player_elevation}")
        elif tile in ("water_river","water_lake","water_pond","water","deep_water","waterfall"):
            maximum=int(self.map_data.get("water_depth",[[self._default_water_depth(tile)]])[y][x])
            old_depth=int(self.player_depth)
            self.player_depth=max(0,min(maximum,int(self.player_depth)-int(delta)))
            self._force_elevation_redraw=(old_depth != self.player_depth)
            self.status.set("At the water surface." if self.player_depth==0 else f"Underwater depth: {self.player_depth} / {maximum}")
        else:
            return
        self._redraw()

    def _move(self,dx,dy):
        started = time.perf_counter()
        try:
            return self._move_impl(dx,dy)
        finally:
            self._record_performance_sample("move", (time.perf_counter()-started)*1000.0)

    def _move_impl(self,dx,dy):
        if self.view=="planet" and self.mode=="play":
            nx=max(0,min(self.WORLD_W-1,self.player[0]+dx)); ny=max(0,min(self.WORLD_H-1,self.player[1]+dy))
            if self.world[ny][nx] in ("~","≈","^") and not self.flight_test_enabled:
                self.status.set("That terrain blocks walking. Enable Flight Test Mode to fly over it."); return
            self.player=[nx,ny]; self._update_world_player_marker(); return
        if self.view!="local" or self.mode!="play": return
        nx,ny=self.player[0]+dx,self.player[1]+dy
        if not (0<=nx<self.map_data["width"] and 0<=ny<self.map_data["height"]):
            if self.map_data.get("generated") and not self.map_data.get("fixed_area_placeholder"):
                self._transition_generated_region(dx,dy)
            return
        tile=self.map_data["tiles"][ny][nx]
        allowed, reason = self._can_enter_local_tile(self.player, (nx,ny), self.map_data)
        if not allowed:
            self.status.set(reason); return
        self._ensure_map_layers(self.map_data)
        target_elevation=int(self.map_data["elevation"][ny][nx])
        blocking=None if self.flight_test_enabled else next((e for e in self.map_data.get("entities",[]) if int(e.get("x",-1))==nx and int(e.get("y",-1))==ny and (e.get("type")=="npc" or e.get("blocks_movement",False))),None)
        if blocking:
            self.status.set("An NPC or blocking object is there. Right-click to interact."); return
        old_elevation=int(self.map_data.get("elevation",[[0]])[self.player[1]][self.player[0]])
        old_depth=int(self.player_depth)
        self.player=[nx,ny]
        if not self.flight_test_enabled:
            self.player_elevation=int(self.map_data.get("elevation",[[0]])[ny][nx])
        if tile not in ("water_river","water_lake","water_pond","water","deep_water","waterfall"):
            self.player_depth=0
        else:
            max_depth=int(self.map_data.get("water_depth",[[self._default_water_depth(tile)]])[ny][nx])
            self.player_depth=min(int(self.player_depth),max_depth)
        if tile=="cave_entrance":
            self._enter_cave_at(nx,ny)
            return
        door=next((e for e in self.map_data.get("entities",[]) if int(e.get("x",-1))==nx and int(e.get("y",-1))==ny and e.get("interaction")=="door"),None)
        if tile=="door" or door:
            if door and door.get("destination_map"):
                self._transition_to_map(door)
                return
            if self._map_return_stack:
                previous=self._map_return_stack.pop()
                self.map_data=previous["map_data"]; self.player=list(previous["position"])
                self._ensure_map_layers(self.map_data)
                self.player_elevation=int(self.map_data["elevation"][self.player[1]][self.player[0]]); self.player_depth=0
                self.view="local"; self.mode="play"
                self.status.set(f"Returned to {self.map_data.get('name','previous map')}."); self._redraw(); return
            self.status.set("This door is not connected yet. Open Map Maker → Door Connections to configure it.")
        if not self.flight_test_enabled and old_elevation!=self.player_elevation:
            self._force_elevation_redraw=True
            self._redraw()
        elif old_depth!=self.player_depth:
            self._force_elevation_redraw=True
            self._redraw()
        else:
            self._update_local_player_marker()

    def _fixed_location_at(self, x, y):
        """Resolve duplicate atlas coordinates to the intended playable area name."""
        aliases = {
            (41, 45): "West Capitol", (58, 83): "Orange Star City",
            (60, 37): "Central City", (38, 34): "Gingertown",
            (76, 67): "Mount Paozu",
        }
        if (x, y) in aliases:
            return aliases[(x, y)]
        return next((n for n, pos in self.FIXED_LOCATIONS.items() if pos[:2] == (x, y)), None)

    LAYER_NAMES = ("Ground", "Ground Details", "Structures", "Objects", "Entities", "Overhead")

    def _ensure_map_layers(self,data):
        """Upgrade legacy maps in memory; retain the legacy tiles/entities fields for compatibility."""
        w,h=int(data["width"]),int(data["height"])
        layers=data.get("layers")
        if not isinstance(layers,dict): layers={}
        normalized={name:[[None for _ in range(w)] for _ in range(h)] for name in self.LAYER_NAMES}
        for name in self.LAYER_NAMES:
            old=layers.get(name)
            if isinstance(old,list) and len(old)==h and all(isinstance(row,list) and len(row)==w for row in old):
                normalized[name]=[list(row) for row in old]
        # Legacy tiles are imported only into cells not already represented by the new layers.
        for y,row in enumerate(data.get("tiles",[])):
            for x,tile in enumerate(row):
                layer=self._tile_layer(tile)
                if all(normalized[n][y][x] is None for n in self.LAYER_NAMES):
                    normalized[layer][y][x]=tile
        # Entities remain in their established field; the layer is explicit metadata.
        for ent in data.get("entities",[]): ent.setdefault("layer","Entities")
        data["layers"]=normalized
        elevation=data.get("elevation")
        if not isinstance(elevation,list) or len(elevation)!=h or any(not isinstance(row,list) or len(row)!=w for row in elevation):
            data["elevation"]=[[0 for _ in range(w)] for _ in range(h)]
        depth=data.get("water_depth")
        if not isinstance(depth,list) or len(depth)!=h or any(not isinstance(row,list) or len(row)!=w for row in depth):
            data["water_depth"]=[[self._default_water_depth(t) for t in row] for row in data.get("tiles",[["grass"]*w for _ in range(h)])]
        floor=data.get("water_floor")
        if not isinstance(floor,list) or len(floor)!=h or any(not isinstance(row,list) or len(row)!=w for row in floor):
            data["water_floor"]=[["ocean_floor" if t in ("water","deep_water") else ("lake_floor" if t in ("water_lake","water_pond") else ("riverbed" if t in ("water_river","waterfall") else None)) for t in row] for row in data.get("tiles",[["grass"]*w for _ in range(h)])]
        for yy,row in enumerate(data.get("tiles",[])):
            for xx,tile in enumerate(row):
                if tile in ("water","deep_water","water_river","water_lake","water_pond","waterfall"):
                    base="ocean_floor" if tile in ("water","deep_water") else ("lake_floor" if tile in ("water_lake","water_pond") else "riverbed")
                    # Stable coordinate-based scatter keeps a clearly visible mix of
                    # floor, rock and vegetation. Preserve explicit custom floor tiles.
                    roll=((xx*73856093) ^ (yy*19349663) ^ (w*83492791)) % 100
                    current=data["water_floor"][yy][xx]
                    if not current or current in ("ocean_floor","lake_floor","riverbed"):
                        data["water_floor"][yy][xx]="underwater_plant" if roll<22 else ("underwater_rock" if roll<35 else base)
        raw_ramps=data.get("ramp_edges", [])
        normalized_ramps=[]
        for edge in raw_ramps if isinstance(raw_ramps,(list,tuple)) else []:
            try:
                a=(int(edge[0][0]),int(edge[0][1])); b=(int(edge[1][0]),int(edge[1][1]))
                normalized_ramps.append((a,b) if a<=b else (b,a))
            except (TypeError,ValueError,IndexError):
                continue
        # Legacy/editor maps can define a slope tile directly; derive its
        # adjacent connector edges once when the map is normalized.
        if not normalized_ramps:
            climb_tiles={"stairs","ramp","slope_up","slope_down"}
            for yy,row in enumerate(data.get("tiles",[])):
                for xx,tile in enumerate(row):
                    if tile not in climb_tiles: continue
                    here=int(data["elevation"][yy][xx])
                    for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                        nx,ny=xx+dx,yy+dy
                        if 0<=nx<w and 0<=ny<h and abs(int(data["elevation"][ny][nx])-here)<=6 and int(data["elevation"][ny][nx])!=here:
                            a=(xx,yy); b=(nx,ny); normalized_ramps.append((a,b) if a<=b else (b,a))
        ramps=tuple(dict.fromkeys(normalized_ramps))
        # Keep the same object when nothing changed so the ramp index stays valid.
        if data.get("ramp_edges")!=ramps:
            data["ramp_edges"]=ramps
        data.setdefault("weather", {"type":"clear", "intensity":0.0})
        data.setdefault("cave_links", [])
        return data

    def _compose_map_layers_for(self,data):
        w,h=int(data["width"]),int(data["height"])
        result=[["grass" for _ in range(w)] for _ in range(h)]
        for name in self.LAYER_NAMES:
            for y,row in enumerate(data["layers"][name]):
                for x,tile in enumerate(row):
                    if tile is not None: result[y][x]=tile
        data["tiles"]=result

    def _compose_map_layers(self):
        self._ensure_map_layers(self.map_data)
        self._compose_map_layers_for(self.map_data)

    def clear_active_layer(self):
        if self.view!="local" or self.mode!="editor":
            messagebox.showinfo("Layers","Open a local map in Map Maker first.",parent=self.win); return
        layer=self.active_layer.get()
        if self.layer_locked[layer].get():
            self.status.set(f"{layer} is locked; unlock it before clearing."); return
        if not messagebox.askyesno("Clear Layer",f"Clear every tile on the {layer} layer?",parent=self.win): return
        self._push_undo(); self._ensure_map_layers(self.map_data)
        w,h=self.map_data["width"],self.map_data["height"]
        self.map_data["layers"][layer]=[[None for _ in range(w)] for _ in range(h)]
        if layer=="Entities": self.map_data["entities"]=[]
        self._compose_map_layers(); self._redraw(); self.status.set(f"Cleared {layer} layer.")

    def _read_map_template(self, path):
        data=json.loads(path.read_text(encoding="utf-8"))
        w,h=int(data["width"]),int(data["height"]); tiles=data["tiles"]
        if not (1<=w<=500 and 1<=h<=500 and len(tiles)==h and all(len(row)==w for row in tiles)):
            raise ValueError("Map dimensions and tile data do not match.")
        if any(tile not in self.TILE_INFO for row in tiles for tile in row):
            raise ValueError("Map contains an unknown tile type.")
        data.setdefault("entities",[]); data.setdefault("spawn",{"x":w//2,"y":h//2})
        data.setdefault("map_id",path.stem)
        data.setdefault("spawn_points",{})
        data["spawn_points"].setdefault("default",dict(data["spawn"]))
        self._ensure_map_layers(data)
        self._compose_map_layers_for(data)
        for ent in data["entities"]:
            ent["x"]=int(ent["x"]); ent["y"]=int(ent["y"])
            if not (0<=ent["x"]<w and 0<=ent["y"]<h):
                raise ValueError("An entity is outside the map boundaries.")
        return data

    def _load_procedural_config(self):
        defaults={"format_version":3,"entries":[],"fixed_area_overrides":[],"density_profiles":{},"ramp_profiles":{}}
        try:
            if self.procedural_config_path.exists():
                raw=json.loads(self.procedural_config_path.read_text(encoding="utf-8"))
                if isinstance(raw,dict):
                    defaults["entries"]=[e for e in raw.get("entries",[]) if isinstance(e,dict)]
                    defaults["fixed_area_overrides"]=[str(x) for x in raw.get("fixed_area_overrides",[]) if isinstance(x,str)]
                    defaults["density_profiles"]={str(k):v for k,v in raw.get("density_profiles",{}).items() if isinstance(v,dict)}
                    defaults["ramp_profiles"]={str(k):v for k,v in raw.get("ramp_profiles",{}).items() if isinstance(v,(int,float,str))}
        except Exception:
            pass
        return defaults

    def _save_procedural_config(self):
        self.procedural_config_path.parent.mkdir(parents=True,exist_ok=True)
        tmp=self.procedural_config_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self.procedural_config,indent=2),encoding="utf-8")
        tmp.replace(self.procedural_config_path)

    def _world_biome_name(self,wx,wy):
        code=self.world[wy][wx]
        return {"~":"Ocean","≈":"Ocean","^":"Mountains",'"':"Forest",":":"Desert","@":"City","*":"Landmark",".":"Plains"}.get(code,"Plains")

    def _procedural_entries_for(self,planet,biome):
        return [e for e in self.procedural_config.get("entries",[]) if e.get("enabled",True)
                and str(e.get("planet","Earth")).casefold() in ("*",str(planet).casefold())
                and str(e.get("biome","All")).casefold() in ("all",str(biome).casefold())
                and e.get("tile") in self.TILE_INFO]

    def _fixed_procedural_allowed(self,name):
        return name in self.procedural_config.get("fixed_area_overrides",[])

    def _region_display_name(self,wx,wy):
        fixed=self._fixed_location_at(wx,wy)
        if fixed: return fixed
        if self.world[wy][wx]=="@": return f"City {wx},{wy}"
        return "Wilderness"

    def enter_local(self):
        if self.view=="planet" and self.mode=="editor":
            self.status.set("Exit World Map Maker with Earth World Map before entering a local area."); return
        if self.view=="local": return
        x,y=self.player
        fixed=self._fixed_location_at(x,y)
        template=self.map_path/(self._slug(fixed)+".json") if fixed else None
        fixed_opt_in=bool(fixed and self._fixed_procedural_allowed(fixed))
        if template and template.exists() and not fixed_opt_in:
            try:
                data=self._read_map_template(template)
                self.status.set(f"Loaded saved fixed-area map: {template.name}")
                self._finish_enter_local(x,y,data)
            except Exception as exc:
                messagebox.showerror("Fixed Area Map Failed",f"Could not load the saved map for {fixed}:\n{exc}",parent=self.win)
                self._finish_enter_local(x,y,self._blank_fixed_area_map(fixed))
            return
        if fixed and not fixed_opt_in:
            self._finish_enter_local(x,y,self._blank_fixed_area_map(fixed))
            return
        key=(x,y)
        data=self._region_cache.get(key)
        if data is not None:
            self._finish_enter_local(x,y,data)
            return
        future=self._region_futures.get(key)
        if future is None and self._region_executor is not None:
            future=self._region_executor.submit(self._load_or_generate_local_map,x,y,self._region_display_name(x,y))
            self._region_futures[key]=future
        self._pending_local_entry=(x,y,fixed or "Wilderness")
        self.status.set("Preparing local terrain…")
        self._schedule_region_poll()

    def _finish_enter_local(self,x,y,data):
        """Install a prepared local map on the Tk thread."""
        self.map_data=data
        self._ensure_map_layers(self.map_data)
        self.local_origin=(x,y)
        sp=self.map_data.get("spawn",{"x":self.map_data["width"]//2,"y":self.map_data["height"]//2})
        self.player=[int(sp["x"]),int(sp["y"])]
        self.player_elevation=int(self.map_data["elevation"][self.player[1]][self.player[0]])
        self.player_depth=0
        self.view="local"; self.mode="play"
        if self.map_data.get("generated") and not self.map_data.get("fixed_area_placeholder"):
            self._region_cache[(x,y)]=self.map_data
        self.status.set(f"Entered {self.map_data['name']} — Local Map. Explore with arrow keys.")
        self._redraw()
        self.canvas.focus_set()
        self._prefetch_adjacent_regions()

    def _blank_fixed_area_map(self,name):
        w,h=60,36; sx,sy=w//2,h//2
        return {"name":name,"map_id":self._slug(name),"planet":"Earth","width":w,"height":h,
                "tiles":[["grass" for _ in range(w)] for _ in range(h)],"entities":[],
                "spawn":{"x":sx,"y":sy},"spawn_points":{"default":{"x":sx,"y":sy}},
                "generated":False,"fixed_area_placeholder":True}

    def _generated_map_key(self,wx,wy,name,planet="Earth"):
        raw=f"v5-elevation-hydrology-city|{planet}|{wx}|{wy}|{name if self._fixed_procedural_allowed(name) else 'wilderness'}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]

    def _load_or_generate_local_map(self,wx,wy,name):
        planet="Earth"; key=self._generated_map_key(wx,wy,name,planet)
        path=self.generated_map_path/(key+".json")
        if path.exists():
            try:
                raw=json.loads(path.read_text(encoding="utf-8"))
                if raw.get("generated"):
                    # Reuse only caches produced by the current generator. Older
                    # generated regions must be regenerated, not loaded as templates.
                    if int(raw.get("generation_version",0)) >= 4:
                        w,h=int(raw["width"]),int(raw["height"])
                        tiles=raw["tiles"]
                        if 1<=w<=500 and 1<=h<=500 and len(tiles)==h and all(len(row)==w for row in tiles):
                            if all(tile in self.TILE_INFO for row in tiles for tile in row):
                                raw.setdefault("entities",[])
                                raw.setdefault("spawn",{"x":w//2,"y":h//2})
                                raw.setdefault("world_coordinates",[wx,wy])
                                if int(raw.get("generation_version",0)) < 6:
                                    elev=raw.get("elevation") or [[0]*w for _ in range(h)]
                                    raw["water_depth"]=self._build_water_depth(tiles,elev,wx,wy)
                                    raw["generation_version"]=6
                                    try: path.write_text(json.dumps(raw,separators=(",",":"),ensure_ascii=False),encoding="utf-8")
                                    except OSError: pass
                                return raw
                    # Stale generated cache: fall through and regenerate below.
                else:
                    return self._read_map_template(path)
            except Exception:
                pass
        data=self._generate_local_map(wx,wy,name)
        data["generated_cache_key"]=key
        data["biome"]=self._world_biome_name(wx,wy)
        data["planet"]=planet
        try:
            path.parent.mkdir(parents=True,exist_ok=True)
            tmp=path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(data,separators=(",",":"),ensure_ascii=False),encoding="utf-8")
            tmp.replace(path)
        except Exception:
            pass
        return data

    def _river_edge_y(self, boundary_x, world_y, biome, height):
        """Return a shared river crossing coordinate for both maps touching an east/west edge."""
        raw=f"{self.world_seed}|river-edge|{boundary_x}|{world_y}".encode("utf-8")
        value=int(hashlib.sha256(raw).hexdigest()[:8],16)
        margin=max(8,height//12)
        return margin + value % max(1,height-2*margin)

    def _biome_density_profile(self, planet, biome):
        """Return saved biome density multipliers (percent) with sensible defaults."""
        defaults={
            "Forest":{"vegetation":75,"detail":45,"water":35},
            "Plains":{"vegetation":30,"detail":35,"water":25},
            "Desert":{"vegetation":5,"detail":25,"water":8},
            "Mountains":{"vegetation":20,"detail":45,"water":20},
            "Ocean":{"vegetation":0,"detail":5,"water":100},
            "City":{"vegetation":8,"detail":12,"water":8},
            "Landmark":{"vegetation":25,"detail":25,"water":20},
            "Alien / Exotic":{"vegetation":35,"detail":40,"water":30},
        }
        base=defaults.get(biome,defaults["Plains"]).copy()
        saved=self.procedural_config.get("density_profiles",{}).get(f"{planet}|{biome}",{})
        for key in base:
            try: base[key]=max(0,min(200,int(saved.get(key,base[key]))))
            except (TypeError,ValueError): pass
        return base

    def _biome_ramp_frequency(self, planet, biome):
        """Percentage of eligible elevation edges that receive a ramp in new regions."""
        defaults={"Mountains":80,"Forest":80,"Plains":80,"Landmark":80,
                  "Desert":80,"Alien / Exotic":80,"Ocean":0,"City":0}
        raw=self.procedural_config.get("ramp_profiles",{}).get(f"{planet}|{biome}",defaults.get(biome,80))
        try: return max(0,min(100,int(raw)))
        except (TypeError,ValueError): return defaults.get(biome,80)

    @staticmethod
    def _default_tile_placement(tile, category):
        """Return sensible ecological placement defaults for a procedural tile rule."""
        t=str(tile).casefold()
        if t.startswith("bush_") or t in ("flower", "fern"):
            return {"placement":"Clustered","min_spacing":9,"cluster_min":2,"cluster_max":4,"avoid_water":True}
        if t in ("tree", "forest", "pine_tree", "autumn_tree"):
            return {"placement":"Clustered","min_spacing":12,"cluster_min":3,"cluster_max":7,"avoid_water":True}
        if t in ("boulder", "rock", "cactus", "fallen_log") or "boulder" in t:
            return {"placement":"Scattered","min_spacing":7,"cluster_min":1,"cluster_max":1,"avoid_water":True}
        if t in ("reeds", "reed"):
            return {"placement":"Edge-based","min_spacing":5,"cluster_min":1,"cluster_max":2,"avoid_water":False}
        if category == "Natural Detail":
            return {"placement":"Scattered","min_spacing":8,"cluster_min":1,"cluster_max":2,"avoid_water":True}
        return {"placement":"Grouped","min_spacing":7,"cluster_min":2,"cluster_max":3,"avoid_water":True}

    @staticmethod
    def _lake_cells(cx,cy,radius,rng,width,height):
        """Cells of one irregular lake. Radius is in rows; columns are narrower on screen."""
        aspect=0.75
        stretch=rng.uniform(0.75,1.35); angle=rng.uniform(0,math.pi)
        wobble=[(k,rng.uniform(lo,hi),rng.uniform(0,math.tau))
                for k,lo,hi in ((2,.05,.18),(3,.05,.14),(5,.03,.09),(9,.01,.05))]
        reach=radius*max(stretch,1/stretch)*1.46
        cells=[]
        for y in range(max(3,int(cy-reach)),min(height-3,int(cy+reach)+1)):
            for x in range(max(3,int(cx-reach/aspect)),min(width-3,int(cx+reach/aspect)+1)):
                u=(x-cx)*aspect; v=y-cy
                a=u*math.cos(angle)+v*math.sin(angle); b=v*math.cos(angle)-u*math.sin(angle)
                a/=radius*stretch; b*=stretch/radius
                theta=math.atan2(b,a)
                if math.hypot(a,b)<=1+sum(amp*math.sin(k*theta+phase) for k,amp,phase in wobble):
                    cells.append((x,y))
        return cells

    @staticmethod
    def _shore_distances(cells):
        """Steps from each cell to the nearest cell outside the set (shoreline = 1)."""
        steps=((1,0),(-1,0),(0,1),(0,-1))
        dist={(x,y):1 for x,y in cells if any((x+dx,y+dy) not in cells for dx,dy in steps)}
        queue=list(dist)
        for x,y in queue:
            for dx,dy in steps:
                n=(x+dx,y+dy)
                if n in cells and n not in dist:
                    dist[n]=dist[(x,y)]+1; queue.append(n)
        return dist

    # Deepest floor allowed for each water body. Elevation never goes below -MAX_DEPTH.
    MAX_DEPTH=50
    WATER_MAX_DEPTH={"water_pond":5,"water_river":8,"waterfall":8,"water_lake":25,"water":50,"deep_water":50}
    # How many levels the floor drops for each tile further from the shore.
    WATER_SLOPE={"water_pond":1.4,"water_river":1.8,"waterfall":1.8,"water_lake":1.5,"water":1.0,"deep_water":1.0}

    def _depth_noise(self,gx,gy,scale):
        """Smooth, repeatable noise in -1..1 using global coordinates (no region seams)."""
        fx,fy=gx/scale,gy/scale; x0,y0=math.floor(fx),math.floor(fy)
        tx,ty=fx-x0,fy-y0; tx=tx*tx*(3-2*tx); ty=ty*ty*(3-2*ty)
        def corner(x,y):
            n=(x*374761393+y*668265263+int(self.world_seed)*2147483647+scale*1442695041)&0xffffffff
            n=((n^(n>>13))*1274126177)&0xffffffff
            return ((n^(n>>16))&0xffff)/32767.5-1.0
        top=corner(x0,y0)*(1-tx)+corner(x0+1,y0)*tx
        bottom=corner(x0,y0+1)*(1-tx)+corner(x0+1,y0+1)*tx
        return top*(1-ty)+bottom*ty

    def _build_water_depth(self,tiles,elevation,wx,wy,lake_cells=()):
        """Depth grid: shallow shores, uneven floor, gradually deeper toward the middle."""
        h,w=len(tiles),len(tiles[0])
        water=set(self.WATER_MAX_DEPTH)
        ocean_region=self._world_biome_name(wx,wy)=="Ocean"
        # Distance to shore. Region edges are not shores, so rivers stay continuous.
        dist={}
        for y in range(h):
            for x in range(w):
                if tiles[y][x] in water and any(0<=x+dx<w and 0<=y+dy<h and tiles[y+dy][x+dx] not in water for dx,dy in ((1,0),(-1,0),(0,1),(0,-1))):
                    dist[(x,y)]=1.0
        queue=[(1.0,x,y) for x,y in dist]
        heapq.heapify(queue)
        while queue:
            d,x,y=heapq.heappop(queue)
            if d>dist[(x,y)]: continue
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
                nx,ny=x+dx,y+dy
                nd=d+(1.414 if dx and dy else 1.0)
                if 0<=nx<w and 0<=ny<h and tiles[ny][nx] in water and nd<dist.get((nx,ny),1e9):
                    dist[(nx,ny)]=nd; heapq.heappush(queue,(nd,nx,ny))
        # Ocean regions deepen with distance from the nearest non-ocean region.
        coasts=[(rx*w,ry*h) for rx in (-1,0,1) for ry in (-1,0,1)
                if ocean_region and self._world_biome_name(wx+rx,wy+ry)!="Ocean"]
        depth=[[0 for _ in range(w)] for _ in range(h)]
        for y in range(h):
            for x in range(w):
                tile=tiles[y][x]
                if tile not in water: continue
                # A river crossing a lake takes the lake's depth, not a shallow strip.
                kind="water_lake" if (x,y) in lake_cells else tile
                if ocean_region and kind in ("water","deep_water"):
                    d=min([math.hypot(max(cx-x,0,x-(cx+w-1)),max(cy-y,0,y-(cy+h-1))) for cx,cy in coasts]+[120.0])
                    d=max(1.0,d)
                    base=1+(d-1)*0.5
                else:
                    d=dist.get((x,y),120.0)
                    base=1+(d-1)*self.WATER_SLOPE[kind]
                limit=self.WATER_MAX_DEPTH[kind]
                base=min(base,limit*0.9)
                gx,gy=wx*w+x,wy*h+y
                bumps=0.65*self._depth_noise(gx,gy,9)+0.35*self._depth_noise(gx,gy,3)
                rough=min(6.0,max(1.0,base*0.3))*min(1.0,(d-1)/2.0)
                floor_limit=self.MAX_DEPTH+int(elevation[y][x])
                depth[y][x]=max(1,min(limit,floor_limit,int(round(base+bumps*rough*1.6))))
        return depth

    def _generate_local_map(self,wx,wy,name):
        # Five times the former width and height: 60x36 -> 300x180 (25x the area).
        seed=(self.world_seed ^ (wx*73856093) ^ (wy*19349663)) & 0xffffffff
        rng=random.Random(seed)
        w,h=300,180
        biome=self._world_biome_name(wx,wy)
        terrain={"Desert":"sand_pale","Mountains":"mountain_scree","Forest":"grass","Ocean":"deep_water","City":"grass","Landmark":"grass","Plains":"grass"}.get(biome,"grass")
        tiles=[[terrain for _ in range(w)] for _ in range(h)]
        entries=self._procedural_entries_for("Earth",biome)
        by_category={}
        for entry in entries: by_category.setdefault(entry.get("category","Ground"),[]).append(entry)
        density=self._biome_density_profile("Earth",biome)

        # Placeholder content is intentionally restrained; configured categories
        # replace their placeholder layer below.
        placeholder_veg={"Forest":0.055,"Plains":0.012,"City":0.002,"Landmark":0.008}.get(biome,0.0)
        placeholder_detail={"Desert":0.012,"Mountains":0.016}.get(biome,0.0)
        if not by_category.get("Vegetation"):
            for y in range(2,h-2):
                for x in range(2,w-2):
                    if rng.random()<placeholder_veg:
                        tiles[y][x]="tree" if rng.random()<0.78 else "flower"
        if not by_category.get("Natural Detail") and placeholder_detail:
            for y in range(2,h-2):
                for x in range(2,w-2):
                    if rng.random()<placeholder_detail: tiles[y][x]="rock"

        ground=by_category.get("Ground",[])
        if ground:
            weights=[max(1,int(item.get("frequency",10))) for item in ground]
            ground_tiles=[item["tile"] for item in ground]
            for y in range(h):
                for x in range(w):
                    if tiles[y][x] in ("tree","flower","rock","water","deep_water","water_river","water_lake","water_pond","cave"):
                        continue
                    tiles[y][x]=rng.choices(ground_tiles,weights=weights,k=1)[0]

        # Feature rules now have their own ecological behavior. Frequency controls
        # approximate feature coverage; placement controls the shape/distribution.
        occupied=set()
        water_tiles={"water","deep_water","water_river","water_lake","water_pond"}
        for category, density_key in (("Vegetation","vegetation"),("Natural Detail","detail")):
            multiplier=density[density_key]
            if multiplier<=0: continue
            for entry in by_category.get(category,[]):
                tile=entry["tile"]
                frequency=max(0,min(100,int(entry.get("frequency",10))))
                if frequency<=0: continue
                defaults=self._default_tile_placement(tile,category)
                placement=str(entry.get("placement",defaults["placement"]))
                min_spacing=max(0,min(40,int(entry.get("min_spacing",defaults["min_spacing"]))))
                cluster_min=max(1,min(10,int(entry.get("cluster_min",defaults["cluster_min"]))))
                cluster_max=max(cluster_min,min(12,int(entry.get("cluster_max",defaults["cluster_max"]))))
                avoid_water=bool(entry.get("avoid_water",defaults["avoid_water"]))
                # Keep target counts proportional to region size and rule frequency.
                divisor={"Scattered":420,"Grouped":650,"Clustered":900,"Formation":1250,"Edge-based":850,"Rare landmark":4200}.get(placement,700)
                target_anchors=max(0,int((w*h)*(frequency/100.0)*(multiplier/100.0)/divisor))
                if placement=="Rare landmark": target_anchors=max(1,target_anchors) if frequency>=20 else target_anchors
                anchors=[]
                attempts=max(target_anchors*18,80)
                for _ in range(attempts):
                    if len(anchors)>=target_anchors: break
                    x=rng.randrange(3,w-3); y=rng.randrange(3,h-3)
                    if abs(x-w//2)<=4 and abs(y-h//2)<=4: continue
                    if any((x-ax)**2+(y-ay)**2 < max(16,min_spacing*min_spacing) for ax,ay in anchors): continue
                    if (x,y) in occupied: continue
                    if avoid_water and tiles[y][x] in water_tiles: continue
                    if placement=="Edge-based":
                        near_water=any(0<=x+dx<w and 0<=y+dy<h and tiles[y+dy][x+dx] in water_tiles
                                       for dx,dy in ((1,0),(-1,0),(0,1),(0,-1),(2,0),(-2,0),(0,2),(0,-2)))
                        if not near_water: continue
                    anchors.append((x,y))
                for ax,ay in anchors:
                    if placement in ("Scattered","Rare landmark"):
                        radius=0
                    elif placement=="Grouped":
                        radius=rng.randint(1,max(1,min(2,cluster_max)))
                    elif placement=="Formation":
                        radius=rng.randint(cluster_min,cluster_max)
                    else:
                        radius=rng.randint(cluster_min,cluster_max)
                    for oy in range(-radius,radius+1):
                        for ox in range(-radius,radius+1):
                            tx,ty=ax+ox,ay+oy
                            if not (1<=tx<w-1 and 1<=ty<h-1): continue
                            if ox*ox+oy*oy>radius*radius+rng.randint(0,2): continue
                            if (tx,ty) in occupied: continue
                            if avoid_water and tiles[ty][tx] in water_tiles: continue
                            # Irregular gaps prevent perfect circular blobs.
                            chance=1.0 if radius==0 else (0.58 if placement=="Formation" else 0.68)
                            if rng.random()<chance:
                                tiles[ty][tx]=tile
                                occupied.add((tx,ty))

        # Rivers remain continuous and edge-aligned. The density profile affects
        # whether a configured river is present; frequency controls width/meander.
        water_entries=list(by_category.get("Water",[]))
        if not water_entries and biome in ("Forest","Plains","Mountains","Desert"):
            defaults={"Forest":[("water_river",9),("water_lake",8),("water_pond",5)],
                      "Plains":[("water_river",6),("water_lake",4)],
                      "Mountains":[("water_river",10),("water_lake",3)],
                      "Desert":[("water_pond",2)]}
            water_entries=[{"tile":tile,"frequency":freq} for tile,freq in defaults[biome]]
        river_entries=[e for e in water_entries if e.get("tile")=="water_river"]
        if river_entries and density["water"]>0:
            river_entry=max(river_entries,key=lambda e:int(e.get("frequency",1)))
            river_tile=river_entry["tile"]
            left_y=self._river_edge_y(wx,wy,biome,h)
            right_y=self._river_edge_y(wx+1,wy,biome,h)
            phase=(seed%10000)/10000.0*math.tau
            amplitude=max(3,min(12,int(river_entry.get("frequency",10))))
            for x in range(w):
                t=x/max(1,w-1)
                center=int(left_y+(right_y-left_y)*t + math.sin(t*math.pi*2+phase)*amplitude*math.sin(math.pi*t))
                half_width=3+min(2,int(river_entry.get("frequency",10))//35)
                for y in range(max(1,center-half_width),min(h-1,center+half_width+1)):
                    tiles[y][x]=river_tile

        # Lakes and ponds: mixed size classes with uneven shorelines.
        lakes=[]; placed_lakes=[]
        for entry in water_entries:
            tile=entry["tile"]
            if tile=="water_river": continue
            frequency=max(0,min(100,int(entry.get("frequency",10))))
            anchor_chance=(frequency/100.0)*(density["water"]/100.0)/180.0
            anchors=[]
            for y in range(10,h-10):
                for x in range(10,w-10):
                    if rng.random()<anchor_chance and all((x-ax)**2+(y-ay)**2>=28**2 for ax,ay in anchors):
                        anchors.append((x,y))
            for x,y in anchors:
                if tile=="water_pond":
                    radius=rng.uniform(1.5,4.0)
                else:
                    low,high=rng.choices([(2.5,4.5),(5,8),(9,13),(15,21)],weights=[30,35,23,12])[0]
                    radius=rng.uniform(low,high)
                # Large lakes are moved inward so the region edge does not slice them.
                margin_x=int(radius*2)+4; margin_y=int(radius*1.5)+4
                x=max(margin_x,min(w-1-margin_x,x)); y=max(margin_y,min(h-1-margin_y,y))
                cells=self._lake_cells(x,y,radius,rng,w,h)
                if any(abs(cx-w//2)<=6 and abs(cy-h//2)<=6 for cx,cy in cells): continue
                if any(math.hypot((x-ox)*0.75,y-oy)<(radius+other)*1.25+4 for ox,oy,other in placed_lakes): continue
                placed_lakes.append((x,y,radius))
                for tx,ty in cells:
                    if tiles[ty][tx]!="water_river": tiles[ty][tx]=tile
                lakes.append(cells)

        # Elevation is generated from overlapping, interpolated noise fields.
        # This produces connected ridges, valleys and broad plateaus instead of
        # the old isolated circular mounds. Mountain ranges can reach 40 levels.
        elevation=[[0 for _ in range(w)] for _ in range(h)]
        ramp_edges=[]
        if biome in ("Mountains","Forest","Plains","Landmark"):
            def smooth_noise(scale, salt):
                gw=max(2,math.ceil((w-1)/scale)+1); gh=max(2,math.ceil((h-1)/scale)+1)
                grid=[[rng.random() for _ in range(gw)] for _ in range(gh)]
                field=[[0.0 for _ in range(w)] for _ in range(h)]
                for yy in range(h):
                    fy=yy/scale; gy=min(gh-2,int(fy)); ty=fy-gy; ty=ty*ty*(3-2*ty)
                    for xx in range(w):
                        fx=xx/scale; gx=min(gw-2,int(fx)); tx=fx-gx; tx=tx*tx*(3-2*tx)
                        a=grid[gy][gx]*(1-tx)+grid[gy][gx+1]*tx
                        b=grid[gy+1][gx]*(1-tx)+grid[gy+1][gx+1]*tx
                        field[yy][xx]=a*(1-ty)+b*ty
                return field
            broad=smooth_noise(54,1); middle=smooth_noise(23,2); detail=smooth_noise(9,3)
            max_height={"Mountains":48,"Forest":18,"Plains":9,"Landmark":24}[biome]
            for yy in range(h):
                for xx in range(w):
                    n=broad[yy][xx]*0.62+middle[yy][xx]*0.28+detail[yy][xx]*0.10
                    # Keep large lowlands while allowing long, irregular ridges.
                    shaped=max(0.0,min(1.0,(n-0.30)/0.66))
                    if biome=="Mountains":
                        ridge=max(0.0,1.0-abs((middle[yy][xx]-0.5)*2.0))
                        shaped=max(0.0,min(1.0,shaped*0.78+ridge*0.22))
                    level=min(40,int(round((shaped**1.18)*max_height)))
                    if tiles[yy][xx] in water_tiles: level=min(level,1)
                    elevation[yy][xx]=level
                    if level>=8 and tiles[yy][xx] in ("grass","grass_light","grass_dark","grass_patchy"):
                        tiles[yy][xx]="hill_grass" if level<20 else "highland_grass"
                    if level>=24 and tiles[yy][xx] in ("rock","boulder","mountain"):
                        tiles[yy][xx]="mountain_scree"
            # Each lake has a flat surface, a walkable level shore, then a gentle rise.
            for cells in lakes:
                level=min(elevation[ty][tx] for tx,ty in cells)
                seen=set(cells); ring=list(seen)
                for tx,ty in ring: elevation[ty][tx]=level
                for step in range(1,13):
                    outer=[]
                    for tx,ty in ring:
                        for n in ((tx+1,ty),(tx-1,ty),(tx,ty+1),(tx,ty-1)):
                            if 0<=n[0]<w and 0<=n[1]<h and n not in seen:
                                seen.add(n); outer.append(n)
                                elevation[n[1]][n[0]]=min(elevation[n[1]][n[0]],level+max(0,step-2))
                    ring=outer
            # Only genuinely abrupt escarpments become cliffs; ordinary slopes
            # remain walkable and visually continuous.
            for yy in range(1,h-1):
                for xx in range(1,w-1):
                    if any(abs(elevation[yy][xx]-elevation[yy+dy][xx+dx])>=7 for dx,dy in ((1,0),(-1,0),(0,1),(0,-1))):
                        if tiles[yy][xx] not in water_tiles and tiles[yy][xx] not in ("pine_tree","autumn_tree","bush_green","bush_dark"):
                            tiles[yy][xx]="cliff_face"
        # Build configurable ramp connections across eligible elevation edges.
        # Cliff faces created by the elevation pass are valid ramp endpoints;
        # otherwise the very terrain needing access would exclude itself.
        ramp_candidates=[]
        ramp_frequency=self._biome_ramp_frequency("Earth",biome)
        if biome in ("Mountains", "Forest", "Plains", "Landmark", "Desert", "Alien / Exotic") and ramp_frequency>0:
            blocked_ramp=("water","deep_water","water_river","water_lake","water_pond","waterfall",
                          "cave_wall","pine_tree","autumn_tree","boulder","rock","mountain",
                          "wall","cave_entrance")
            for y in range(1,h-1):
                for x in range(1,w-1):
                    for dx,dy in ((1,0),(0,1)):
                        nx,ny=x+dx,y+dy
                        diff=abs(int(elevation[y][x])-int(elevation[ny][nx]))
                        if diff<=0: continue
                        if tiles[y][x] in blocked_ramp or tiles[ny][nx] in blocked_ramp: continue
                        # A ramp is a real edge connection. It may bridge even
                        # a steep contour; climbing skills can add costs later.
                        ramp_candidates.append((rng.random(),(x,y),(nx,ny)))
            # The configured percentage applies to eligible elevation edges,
            # rather than a tiny fixed count per region. This makes access
            # predictable across map sizes and biomes.
            ramp_candidates.sort(key=lambda item:item[0])
            ramp_count=round(len(ramp_candidates)*ramp_frequency/100.0)
            for _roll,a,b in ramp_candidates[:ramp_count]:
                ax,ay=a; bx,by=b
                low,high=(a,b) if elevation[ay][ax] < elevation[by][bx] else (b,a)
                lx,ly=low; hx,hy=high
                # Keep underlying terrain on multi-edge junctions; movement
                # authority comes from ramp_edges, not from the display glyph.
                if tiles[ly][lx] not in ("slope_up","slope_down"): tiles[ly][lx]="slope_up"
                if tiles[hy][hx] not in ("slope_up","slope_down"): tiles[hy][hx]="slope_down"
                ramp_edges.append((tuple(a),tuple(b)))
        # Cave mouths in rocky/highland regions.
        if biome in ("Mountains","Forest","Landmark"):
            cave_count=2 if biome=="Mountains" else 1
            placed=0; attempts=0
            while placed<cave_count and attempts<300:
                attempts+=1; cx=rng.randrange(8,w-8); cy=rng.randrange(8,h-8)
                if elevation[cy][cx]>=2 and tiles[cy][cx] not in water_tiles and tiles[cy][cx] not in ("pine_tree","autumn_tree","bush_green","bush_dark"):
                    tiles[cy][cx]="cave_entrance"; placed+=1
        # City blocks: 3-tile carriageway plus one-tile sidewalks on both sides.
        # Blocks between road bands are subdivided into buildable rectangular lots.
        city_lots=[]
        entities=[]
        if biome=="City":
            tiles=[["grass" for _ in range(w)] for _ in range(h)]
            city_cfg_path=self.map_path.parent/"city_generation_rules.json"
            try: city_cfg=json.loads(city_cfg_path.read_text(encoding="utf-8"))
            except Exception: city_cfg={}
            road_width=max(1,min(7,int(city_cfg.get("road_width",3))))
            if road_width%2==0: road_width=min(7,road_width+1)
            sidewalk_width=max(1,min(3,int(city_cfg.get("sidewalk_width",1))))
            margin=road_width//2+sidewalk_width
            prefab_folder=self.map_path.parent/"city_buildings"
            prefab_rules=[r for r in city_cfg.get("buildings",[]) if isinstance(r,dict)]
            prefab_data=[]
            for rule in prefab_rules:
                try:
                    prefab_path=prefab_folder/str(rule.get("prefab",""))
                    pdata=json.loads(prefab_path.read_text(encoding="utf-8"))
                    if pdata.get("prefab_type")=="city_building": prefab_data.append((rule,pdata))
                except Exception: pass
            max_pw=max([int(d.get("width",1)) for _,d in prefab_data]+[1])
            max_ph=max([int(d.get("height",1)) for _,d in prefab_data]+[1])
            # Lot dimensions are based on the largest enabled building so the
            # street grid never generates plots too small for assigned prefabs.
            street_band=road_width+2*sidewalk_width
            block_w=max(max_pw+2*(margin+1),int(city_cfg.get("block_width",max(30,max_pw+2*(margin+1)+6))))
            block_h=max(max_ph+2*(margin+1),int(city_cfg.get("block_height",max(24,max_ph+2*(margin+1)+6))))
            road_xs=list(range(margin+1,w-margin-1,block_w))
            road_ys=list(range(margin+1,h-margin-1,block_h))
            city_spawn=(min(road_xs,key=lambda v:abs(v-w//2)) if road_xs else w//2,
                        min(road_ys,key=lambda v:abs(v-h//2)) if road_ys else h//2)
            # Every street is five tiles wide by default: three asphalt lanes
            # and one sidewalk tile on each side.
            for road_x in road_xs:
                for y in range(h):
                    for ox in range(-margin,margin+1):
                        xx=road_x+ox
                        if 0<=xx<w:
                            tiles[y][xx]="street_asphalt" if abs(ox)<=(road_width-1)//2 else "sidewalk_concrete"
            for road_y in road_ys:
                for x in range(w):
                    for oy in range(-margin,margin+1):
                        yy=road_y+oy
                        if 0<=yy<h:
                            tiles[yy][x]="street_asphalt" if abs(oy)<=(road_width-1)//2 else "sidewalk_concrete"
            for left_road,right_road in zip(road_xs,road_xs[1:]):
                bx=left_road+margin+1; lot_w=right_road-left_road-2*(margin+1)
                for top_road,bottom_road in zip(road_ys,road_ys[1:]):
                    by=top_road+margin+1; lot_h=bottom_road-top_road-2*(margin+1)
                    if lot_w>=max(6,max_pw) and lot_h>=max(6,max_ph):
                        lot={"x":bx,"y":by,"width":lot_w,"height":lot_h}
                        city_lots.append(lot)
                        for yy in range(by,by+lot_h):
                            for xx in range(bx,bx+lot_w): tiles[yy][xx]="dirt"
            # Place each configured building no more often than its city cap.
            placed_counts={}
            for lot in city_lots:
                candidates=[]
                for rule,pdata in prefab_data:
                    cap=max(0,int(rule.get("max_per_city",1)))
                    filename=str(rule.get("prefab",""))
                    cities=rule.get("cities",["*"])
                    if placed_counts.get(filename,0)>=cap: continue
                    if cities and "*" not in cities and name not in cities: continue
                    if int(pdata.get("width",0))<=lot["width"] and int(pdata.get("height",0))<=lot["height"]:
                        candidates.append((rule,pdata))
                if not candidates: continue
                rule,pdata=rng.choice(candidates); filename=str(rule.get("prefab",""))
                placed_counts[filename]=placed_counts.get(filename,0)+1
                px=lot["x"]+(lot["width"]-int(pdata["width"]))//2
                py=lot["y"]+(lot["height"]-int(pdata["height"]))//2
                for yy,row in enumerate(pdata.get("tiles",[])):
                    for xx,building_tile in enumerate(row):
                        if building_tile in self.TILE_INFO and 0<=py+yy<h and 0<=px+xx<w:
                            tiles[py+yy][px+xx]=building_tile
                for ent in pdata.get("entities",[]):
                    clone=dict(ent); clone["x"]=px+int(ent.get("x",0)); clone["y"]=py+int(ent.get("y",0)); entities.append(clone)
        # Water has explicit depth data. Surface cells default to 1-3 levels;
        # underwater floors are stored as terrain beneath the surface layer.
        lake_cells={cell for cells in lakes if any(tiles[cy][cx]=="water_lake" for cx,cy in cells) for cell in cells}
        water_depth=self._build_water_depth(tiles,elevation,wx,wy,lake_cells)
        # A waterfall is placed where a river crosses a sharp elevation drop.
        for y in range(2,h-2):
            for x in range(2,w-2):
                if tiles[y][x]=="water_river" and elevation[y][x]>=1 and any(elevation[y+dy][x+dx]<=elevation[y][x]-2 for dx,dy in ((1,0),(-1,0),(0,1),(0,-1))):
                    tiles[y][x]="waterfall"
        sx,sy=(city_spawn if biome=="City" and "city_spawn" in locals() else (w//2,h//2))
        weather_roll=rng.random()
        if biome in ("Forest","Plains"):
            generated_weather={"type":"storm" if weather_roll<0.035 else ("rain" if weather_roll<0.15 else ("cloudy" if weather_roll<0.38 else "clear")),"intensity":round(rng.uniform(.45,1.0),2) if weather_roll<.15 else (0.35 if weather_roll<.38 else 0.0)}
        elif biome=="Mountains":
            generated_weather={"type":"snow" if weather_roll<.18 else ("storm" if weather_roll<.23 else ("cloudy" if weather_roll<.5 else "clear")),"intensity":round(rng.uniform(.4,1.0),2) if weather_roll<.23 else (0.4 if weather_roll<.5 else 0.0)}
        else:
            generated_weather={"type":"clear","intensity":0.0}
        for ox,oy in ((0,0),(1,0),(-1,0),(0,1),(0,-1)):
            tx,ty=sx+ox,sy+oy
            if tiles[ty][tx] in ("water","deep_water","water_river","water_lake","water_pond","rock","tree","pine_tree","autumn_tree","boulder"):
                tiles[ty][tx]=terrain
        return {"name":name,"map_id":self._slug(name),"planet":"Earth","width":w,"height":h,
                "tiles":tiles,"entities":entities,"spawn":{"x":sx,"y":sy},
                "spawn_points":{"default":{"x":sx,"y":sy}},"elevation":elevation,
                "ramp_edges":ramp_edges,
                "water_depth":water_depth,"water_floor":[[(rng.choices(["underwater_plant","underwater_rock",("ocean_floor" if t in ("water","deep_water") else ("lake_floor" if t in ("water_lake","water_pond") else "riverbed"))],weights=[22,13,65],k=1)[0] if t in water_tiles else None) for t in row] for row in tiles],
                "city_lots":city_lots,"weather":generated_weather,
                "generated":True,"generation_version":6,
                "generation_seed":seed,"world_coordinates":[wx,wy],"biome":biome,
                "density_profile":density,"procedural_profile_used":bool(entries)}

    @staticmethod
    def _default_water_depth(tile):
        return {"water_river":4,"water_lake":12,"deep_water":30,"water":15,"water_pond":3,"waterfall":4}.get(tile,0)

    def toggle_flight_test(self):
        self.flight_test_enabled=bool(self.flight_test_var.get())
        if self.view=="local" and not self.flight_test_enabled:
            # Flight testing can leave the avatar at an arbitrary test altitude.
            # Restore the actual terrain elevation before normal movement resumes.
            self._ensure_map_layers(self.map_data)
            px,py=self.player
            if 0<=py<self.map_data["height"] and 0<=px<self.map_data["width"]:
                self.player_elevation=int(self.map_data["elevation"][py][px])
            self.player_depth=0
            self._force_elevation_redraw=True
        self.status.set("Flight test enabled: terrain and elevation barriers are bypassed." if self.flight_test_enabled else "Flight test disabled: normal terrain and elevation rules restored.")
        if self.view=="local":
            self._redraw()
            if self.flight_test_enabled: self._prefetch_adjacent_regions()

    def _enter_cave_at(self,x,y):
        """Create or load a deterministic cave connected to this surface entrance."""
        key=f"cave_{self.local_origin[0]}_{self.local_origin[1]}_{x}_{y}"
        path=self.map_path/(key+".json")
        if path.exists():
            try: data=self._read_map_template(path)
            except Exception: data=None
        else: data=None
        if data is None:
            w,h=42,28; rng=random.Random(self.world_seed ^ (x*73856093) ^ (y*19349663))
            tiles=[["cave_wall" for _ in range(w)] for _ in range(h)]
            cx,cy=w//2,h//2
            for yy in range(2,h-2):
                for xx in range(2,w-2):
                    if ((xx-cx)/17)**2+((yy-cy)/10)**2<1 and rng.random()>.06: tiles[yy][xx]="cave_floor"
            for _ in range(20):
                xx,yy=rng.randrange(4,w-4),rng.randrange(4,h-4)
                if tiles[yy][xx]=="cave_floor": tiles[yy][xx]=rng.choice(["cave_crystal","cave_stalagmite","cave_stalactite"])
            tiles[h-3][cx]="door"
            data={"name":"Cavern","map_id":key,"map_type":"cave","planet":"Earth","width":w,"height":h,"tiles":tiles,
                  "entities":[{"type":"door","name":"Surface Exit","x":cx,"y":h-3,"interaction":"door","glyph":"↑","door_role":"return"}],
                  "spawn":{"x":cx,"y":h-4},"spawn_points":{"default":{"x":cx,"y":h-4}},
                  "elevation":[[0 for _ in range(w)] for _ in range(h)],"water_depth":[[0 for _ in range(w)] for _ in range(h)],"water_floor":[[None for _ in range(w)] for _ in range(h)],"weather":{"type":"clear","intensity":0}}
            try: path.write_text(json.dumps(data,indent=2),encoding="utf-8")
            except Exception: pass
        self._map_return_stack.append({"map_data":self.map_data,"position":list(self.player)})
        self.map_data=data; self.view="local"; self.mode="play"; self.player=[int(data["spawn"].get("x",1)),int(data["spawn"].get("y",1))]
        self.player_elevation=0; self.player_depth=0
        self._ensure_map_layers(self.map_data); self._redraw(); self.status.set("Entered cave. The exit returns to the surface.")

    def open_elevation_tool(self):
        if self.view!="local":
            messagebox.showinfo("Elevation Painter","Enter or open a local map first.",parent=self.win); return
        self._ensure_map_layers(self.map_data)
        value=simpledialog.askinteger("Elevation Painter","Set elevation for subsequently clicked tiles (0–40):\n0 lowland, 1–9 foothills, 10–19 hills, 20–29 highlands, 30–40 mountain heights",initialvalue=self.player_elevation,minvalue=0,maxvalue=40,parent=self.win)
        if value is None: return
        self._elevation_paint_value=value
        self.editor_tool.set("Elevation")
        self.status.set(f"Elevation Painter active: click tiles to set elevation {value}. Use Paint to return to normal editing.")

    def open_water_depth_tool(self):
        if self.view!="local":
            messagebox.showinfo("Water Depth Painter","Open a local map first.",parent=self.win); return
        depth=simpledialog.askinteger("Water Depth Painter","Set underwater depth for clicked tiles (1–50):",initialvalue=3,minvalue=1,maxvalue=50,parent=self.win)
        if depth is None: return
        self._water_depth_paint_value=depth; self.editor_tool.set("Water Depth")
        self.status.set(f"Water Depth Painter active: click water tiles to set depth {depth}.")

    def open_water_floor_tool(self):
        if self.view!="local":
            messagebox.showinfo("Underwater Floor Painter","Open a local map first.",parent=self.win); return
        self.editor_tool.set("Water Floor")
        self.status.set("Underwater Floor Painter active: choose an underwater floor tile in the palette, then click water tiles.")

    def open_weather_editor(self):
        """Set map weather immediately from the editor using readable intensity presets."""
        win=tk.Toplevel(self.win); win.title("Weather Settings"); win.transient(self.win); win.grab_set()
        frame=ttk.Frame(win,padding=12); frame.pack(fill=tk.BOTH,expand=True)
        current=self.map_data.get("weather",{})
        presets={
            "Clear":("clear",0.0), "Cloudy":("cloudy",0.35),
            "Light Rain":("rain",0.28), "Heavy Rain":("rain",0.68),
            "Heavy Storm (Thunder & Lightning)":("storm",1.0),
            "Light Snow":("snow",0.28), "Heavy Snow":("snow",0.68),
            "Blizzard":("snow",1.0),
        }
        current_type=current.get("type","clear"); current_int=float(current.get("intensity",0.0))
        selected="Clear"
        for label,(kind,value) in presets.items():
            if kind==current_type and abs(value-current_int)<0.18: selected=label
        choice=tk.StringVar(value=selected)
        ttk.Label(frame,text="Weather preset").grid(row=0,column=0,sticky="w")
        ttk.Combobox(frame,textvariable=choice,state="readonly",values=list(presets),width=36).grid(row=0,column=1,pady=3)
        ttk.Label(frame,text="Storm intensity controls rain / snow density. Heavy Storm adds periodic lightning flashes.",wraplength=310).grid(row=1,column=0,columnspan=2,sticky="w",pady=(6,2))
        def apply():
            kind,value=presets.get(choice.get(),("clear",0.0))
            self.map_data["weather"]={"type":kind,"intensity":value,"preset":choice.get()}
            self.weather_state=dict(self.map_data["weather"])
            self._weather_flash_until=0
            self._redraw(); win.destroy()
            self.status.set(f"Weather changed to {choice.get()}.")
        ttk.Button(frame,text="Apply Weather",command=apply).grid(row=2,column=0,columnspan=2,sticky="ew",pady=(8,0))

    def open_city_rules_editor(self):
        win=tk.Toplevel(self.win); win.title("City Generation Rules"); win.transient(self.win); win.grab_set(); win.resizable(True,True)
        frame=ttk.Frame(win,padding=12); frame.pack(fill=tk.BOTH,expand=True)
        cfg_path=self.map_path.parent/"city_generation_rules.json"
        try: cfg=json.loads(cfg_path.read_text(encoding="utf-8"))
        except Exception: cfg={"block_width":30,"block_height":24,"road_width":3,"sidewalk_width":1,"buildings":[]}
        vars={k:tk.IntVar(value=int(cfg.get(k,v))) for k,v in (("block_width",30),("block_height",24),("road_width",3),("sidewalk_width",1))}
        for row,(key,label) in enumerate((("block_width","Block / lot grid width"),("block_height","Block / lot grid height"),("road_width","Street width (3 recommended)"),("sidewalk_width","Sidewalk width (1 recommended)"))):
            ttk.Label(frame,text=label).grid(row=row,column=0,sticky="w",pady=2); ttk.Spinbox(frame,from_=1,to=100,textvariable=vars[key],width=8).grid(row=row,column=1,sticky="w")
        ttk.Label(frame,text="Building placement rules",font=("Segoe UI",10,"bold")).grid(row=5,column=0,columnspan=2,sticky="w",pady=(8,2))
        folder=self.map_path.parent/"city_buildings"; folder.mkdir(parents=True,exist_ok=True)
        prefabs=sorted(x.name for x in folder.glob("*.json"))
        prefab=tk.StringVar(value=prefabs[0] if prefabs else "")
        cap=tk.IntVar(value=1); city_name=tk.StringVar(value="*")
        ttk.Label(frame,text="Building prefab").grid(row=6,column=0,sticky="w")
        ttk.Combobox(frame,textvariable=prefab,values=prefabs,state="readonly",width=24).grid(row=6,column=1,sticky="ew")
        ttk.Label(frame,text="Maximum appearances per city").grid(row=7,column=0,sticky="w")
        ttk.Spinbox(frame,from_=0,to=100,textvariable=cap,width=8).grid(row=7,column=1,sticky="w")
        ttk.Label(frame,text="City name (* = every city)").grid(row=8,column=0,sticky="w")
        ttk.Entry(frame,textvariable=city_name,width=24).grid(row=8,column=1,sticky="ew")
        rules=tk.Listbox(frame,height=5,width=45)
        rules.grid(row=9,column=0,columnspan=2,sticky="nsew",pady=4)
        def refresh_rules():
            rules.delete(0,tk.END)
            for item in cfg.setdefault("buildings",[]): rules.insert(tk.END,f"{item.get('prefab')} — max {item.get('max_per_city',1)} — {', '.join(item.get('cities',['*']))}")
        def add_rule():
            if not prefab.get(): return
            cfg.setdefault("buildings",[]).append({"prefab":prefab.get(),"max_per_city":max(0,int(cap.get())),"cities":[city_name.get().strip() or "*"]})
            refresh_rules()
        def remove_rule():
            sel=rules.curselection()
            if sel: cfg.setdefault("buildings",[]).pop(sel[0]); refresh_rules()
        ttk.Button(frame,text="Add Building Rule",command=add_rule).grid(row=10,column=0,sticky="ew",pady=2)
        ttk.Button(frame,text="Remove Selected Rule",command=remove_rule).grid(row=10,column=1,sticky="ew",pady=2)
        refresh_rules()
        def save():
            cfg.update({k:int(v.get()) for k,v in vars.items()})
            cfg_path.parent.mkdir(parents=True,exist_ok=True); cfg_path.write_text(json.dumps(cfg,indent=2),encoding="utf-8")
            win.destroy(); self.status.set("City street, lot, and per-city building limits saved. Newly generated city regions will use these settings.")
        ttk.Button(frame,text="Save City Rules",command=save).grid(row=11,column=0,columnspan=2,sticky="ew",pady=(6,0))

    def save_building_prefab(self):
        if self.view!="local":
            messagebox.showinfo("Building Prefab","Open a building map in the Map Maker first.",parent=self.win); return
        name=simpledialog.askstring("Save Building Prefab","Building name:",initialvalue=self.map_data.get("name","Building"),parent=self.win)
        if not name: return
        folder=self.map_path.parent/"city_buildings"; folder.mkdir(parents=True,exist_ok=True)
        data=dict(self.map_data); data["name"]=name.strip(); data["prefab_type"]="city_building"
        path=folder/(self._slug(name)+".json"); path.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding="utf-8")
        self.status.set(f"Building prefab saved: {path.name}. NPCs and map layout are retained.")

    def open_city_building_rules(self):
        """Optional helper API for assigning a prefab's per-city placement cap."""
        folder=self.map_path.parent/"city_buildings"; folder.mkdir(parents=True,exist_ok=True)
        return sorted(folder.glob("*.json"))

    def _animate_environment(self):
        if not self.win.winfo_exists(): return
        self._environment_ticks+=1
        self._environment_frame=(self._environment_frame+1)%64
        if self.view=="local":
            if self.mode=="play" and self.map_data.get("generated") and self._environment_ticks%1360==0:
                biome=self.map_data.get("biome","Plains")
                choices={"Forest":[("clear",.55),("cloudy",.22),("rain",.18),("storm",.05)],
                         "Plains":[("clear",.68),("cloudy",.17),("rain",.12),("storm",.03)],
                         "Mountains":[("clear",.48),("cloudy",.27),("snow",.20),("storm",.05)]}.get(biome,[("clear",.85),("cloudy",.1),("rain",.05)])
                pick=random.random(); running=0.0; chosen="clear"
                for kind,chance in choices:
                    running+=chance
                    if pick<=running: chosen=kind; break
                self.map_data["weather"]={"type":chosen,"intensity":round(random.uniform(.4,1.0),2) if chosen in ("rain","storm","snow") else (.35 if chosen=="cloudy" else 0.0)}
            weather=self.map_data.get("weather",self.weather_state)
            wtype=weather.get("type","clear"); intensity=float(weather.get("intensity",0.0))
            # Water has separate clocks: rivers visibly flow, lakes barely ripple,
            # ponds remain still, and waterfalls animate at a moderate pace.
            if self._environment_ticks%2==0:
                river_frames=["~","∿","≈","∽"]
                lake_frames=["≈","∼","≈","∽"]
                deep_frames=["≈","∽","≈","∼"]
                fall_frames=["║","╎","┃","╏"]
                if self.map_data.get("generated") and not self.map_data.get("fixed_area_placeholder"):
                    for item,tile,gx,gy in getattr(self,"_viewport_water_items",[]):
                        if self.player_depth>0:
                            continue
                        if tile=="water_river":
                            seq=river_frames; clock=4; phase=gx+gy*2
                        elif tile=="water_lake": seq=lake_frames; clock=16; phase=0
                        elif tile in ("water","deep_water"): seq=deep_frames; clock=12; phase=0
                        elif tile=="waterfall": seq=fall_frames; clock=4; phase=0
                        else: continue
                        if self._environment_ticks%clock==0:
                            try: self.canvas.itemconfigure(item,text=seq[((self._environment_ticks//clock)+phase)%len(seq)])
                            except tk.TclError: pass
                else:
                    map_h=len(self.map_data.get("tiles",[])); map_w=len(self.map_data.get("tiles",[[]])[0]) if map_h else 0
                    left=max(0,int((self.canvas.canvasx(0)-12)//self.TILE_W)-1)
                    top=max(0,int((self.canvas.canvasy(0)-34)//self.TILE_H)-1)
                    right=min(map_w-1,int((self.canvas.canvasx(self.canvas.winfo_width())-12)//self.TILE_W)+1)
                    bottom=min(map_h-1,int((self.canvas.canvasy(self.canvas.winfo_height())-34)//self.TILE_H)+1)
                    for y in range(top,bottom+1):
                        row=self.map_data["tiles"][y]
                        for x in range(left,right+1):
                            tile=row[x]
                            if tile=="water_pond" or self.player_depth>0: continue
                            if tile=="water_river": seq=river_frames; clock=2; phase=x+y*2
                            elif tile=="water_lake": seq=lake_frames; clock=8; phase=0
                            elif tile in ("water","deep_water"): seq=deep_frames; clock=6; phase=0
                            elif tile=="waterfall": seq=fall_frames; clock=2; phase=0
                            else: continue
                            if self._environment_ticks%clock==0:
                                tag=f"maptile_{x}_{y}"
                                if self.canvas.find_withtag(tag): self.canvas.itemconfigure(tag,text=seq[((self._environment_ticks//clock)+phase)%len(seq)])
            # A brief screen-wide flash simulates lightning only for the heavy-storm preset.
            if wtype=="storm" and intensity>=0.85 and self._environment_ticks%52==0:
                self.canvas.delete("lightning_flash")
                self.canvas.create_rectangle(self.canvas.canvasx(0),self.canvas.canvasy(0),self.canvas.canvasx(self.canvas.winfo_width()),self.canvas.canvasy(self.canvas.winfo_height()),fill="#e0f2fe",stipple="gray50",outline="",tags=("lightning_flash",))
                self.canvas.tag_raise("lightning_flash")
                self.canvas.tag_raise("local_player_marker")
            elif self._environment_ticks%52==1:
                self.canvas.delete("lightning_flash")
            # Rain/snow particles are persistent canvas items. Their coordinates
            # are updated in place at a low rate instead of deleting/recreating
            # dozens of shapes every animation frame.
            if self._environment_ticks%4==0:
                particle_type="none" if self.player_depth>0 else ("rain" if wtype in ("rain","storm") and intensity>0 else ("snow" if wtype=="snow" and intensity>0 else "none"))
                count=min(30,int((24 if wtype=="rain" else 42)*intensity)) if particle_type=="rain" else (min(16,int(10*intensity)) if particle_type=="snow" else 0)
                if particle_type=="none" or count==0:
                    self.canvas.delete("weather_particles"); self._rain_items=[]; self._rain_canvas=None; self._rain_particle_type=None
                else:
                    if self._rain_canvas!=id(self.canvas) or self._rain_particle_type!=particle_type or len(self._rain_items)!=count or any(not self.canvas.type(item) for item in self._rain_items):
                        self.canvas.delete("weather_particles"); self._rain_items=[]; self._rain_canvas=id(self.canvas); self._rain_particle_type=particle_type
                        for _ in range(count):
                            if particle_type=="rain":
                                item=self.canvas.create_line(0,0,0,0,fill="#7dd3fc" if wtype=="rain" else "#bae6fd",width=1,tags=("weather_particles",))
                            else:
                                item=self.canvas.create_text(0,0,text="*",fill="#e0f2fe",tags=("weather_particles",))
                            self._rain_items.append(item)
                    width=max(1,self.canvas.winfo_width()); height=max(1,self.canvas.winfo_height())
                    left=self.canvas.canvasx(0); top=self.canvas.canvasy(0)
                    for item in self._rain_items:
                        x=left+random.randrange(width); y=top+random.randrange(height)
                        if particle_type=="rain": self.canvas.coords(item,x,y,x-3,y+7)
                        else: self.canvas.coords(item,x,y)
            if wtype not in ("rain","storm","snow"):
                if self._rain_items: self.canvas.delete("weather_particles"); self._rain_items=[]; self._rain_canvas=None; self._rain_particle_type=None
            self._apply_altitude_haze()
        self._environment_after_id=self.win.after(400,self._animate_environment)

    def _transition_generated_region(self, dx, dy):
        """Cross into a preloaded neighbor without rebuilding the visible world."""
        wx,wy=self.local_origin
        next_wx,next_wy=wx+dx,wy+dy
        if not (0<=next_wx<self.WORLD_W and 0<=next_wy<self.WORLD_H):
            self.status.set("You have reached the edge of the known world."); return False
        if self.world[next_wy][next_wx] in ("~","≈","^") and not self.flight_test_enabled:
            self.status.set("That terrain blocks walking. Enable Flight Test Mode to fly over it."); return False
        fixed=self._fixed_location_at(next_wx,next_wy)
        if fixed and not self._fixed_procedural_allowed(fixed):
            self.status.set(f"{fixed} is protected as a handcrafted location. Enter it from the World Map."); return False
        key=(next_wx,next_wy)
        next_map=self._region_cache.get(key)
        if next_map is None:
            future=self._region_futures.get(key)
            if future is not None and future.done():
                try:
                    next_map=future.result()
                    self._region_cache[key]=next_map
                    self._region_futures.pop(key,None)
                except Exception:
                    self._region_futures.pop(key,None)
            if next_map is None:
                if future is None:
                    future=self._region_executor.submit(self._load_or_generate_local_map,next_wx,next_wy,self._region_display_name(next_wx,next_wy))
                    self._region_futures[key]=future
                self._pending_region_transition=(dx,dy)
                self.status.set("Preparing nearby terrain…")
                self._schedule_region_poll()
                return False
        old_x,old_y=self.player
        new_w,new_h=next_map["width"],next_map["height"]
        if dx>0: nx,ny=0,min(new_h-2,max(1,old_y))
        elif dx<0: nx,ny=new_w-1,min(new_h-2,max(1,old_y))
        elif dy>0: nx,ny=min(new_w-2,max(1,old_x)),0
        else: nx,ny=min(new_w-2,max(1,old_x)),new_h-1
        candidates=[]
        for radius in range(0,12):
            offsets=(0,) if radius==0 else tuple(v for pair in ((-radius,radius),) for v in pair)
            for off in offsets:
                cx,cy=(nx,ny+off) if dx else (nx+off,ny)
                if not (0<=cx<new_w and 0<=cy<new_h):
                    continue
                target_tile=next_map["tiles"][cy][cx]
                water_tiles=("water","deep_water","water_river","water_lake","water_pond","waterfall")
                if not self.flight_test_enabled and ((target_tile in self.BLOCKED_TILES and target_tile not in water_tiles) or target_tile in ("cliff_face","cliff_edge","cave_wall","cave_stalagmite","cave_crystal")):
                    continue
                current_data=self.map_data
                current_tile=current_data["tiles"][old_y][old_x]
                current_elev=int(current_data.get("elevation",[[0]])[old_y][old_x])
                target_elev=int(next_map.get("elevation",[[0]])[cy][cx])
                # Neighboring regions have independent local coordinates and
                # no shared ramp-edge record. Permit only level crossings here.
                if not self.flight_test_enabled and current_elev != target_elev:
                    continue
                candidates.append((cx,cy))
            if candidates:
                break
        if not candidates:
            self.status.set("The neighboring region is blocked by impassable terrain or a steep elevation change.")
            return False
        nx,ny=candidates[0]
        self.map_data=next_map
        self._ensure_map_layers(self.map_data)
        self.local_origin=(next_wx,next_wy)
        self.player=[nx,ny]
        if not self.flight_test_enabled:
            self.player_elevation=int(self.map_data["elevation"][ny][nx])
        self.player_depth=0
        self.view="local"; self.mode="play"
        self._region_cache[key]=next_map
        self.status.set(f"Entered {self.map_data.get('biome','Wilderness')} region ({next_wx}, {next_wy}).")
        self._redraw()
        self._prefetch_adjacent_regions()
        return True

    def _shutdown_region_workers(self, event=None):
        """Stop background map workers when the ASCII world window closes."""
        if event is not None and getattr(event, "widget", self.win) is not self.win:
            return
        executor=getattr(self,"_region_executor",None)
        if executor is not None:
            try: executor.shutdown(wait=False,cancel_futures=True)
            except Exception: pass
            self._region_executor=None

    def _prefetch_adjacent_regions(self):
        """Prepare the eight neighboring generated regions without blocking Tk."""
        if self.view!="local" or self.mode!="play" or not self.map_data.get("generated") or self.map_data.get("fixed_area_placeholder"):
            return
        wx,wy=self.local_origin
        self._region_cache[(wx,wy)]=self.map_data
        for dy in (-1,0,1):
            for dx in (-1,0,1):
                if dx==0 and dy==0: continue
                nx,ny=wx+dx,wy+dy
                key=(nx,ny)
                if not (0<=nx<self.WORLD_W and 0<=ny<self.WORLD_H) or (self.world[ny][nx] in ("~","≈","^") and not self.flight_test_enabled):
                    continue
                fixed=self._fixed_location_at(nx,ny)
                if fixed and not self._fixed_procedural_allowed(fixed):
                    continue
                if key not in self._region_cache and key not in self._region_futures and self._region_executor is not None:
                    self._region_futures[key]=self._region_executor.submit(self._load_or_generate_local_map,nx,ny,self._region_display_name(nx,ny))
        self._schedule_region_poll()

    def _schedule_region_poll(self):
        if self._region_poll_id is None and getattr(self,"_region_executor",None) is not None:
            try: self._region_poll_id=self.win.after(80,self._poll_region_prefetch)
            except tk.TclError: self._region_poll_id=None

    def _poll_region_prefetch(self):
        self._region_poll_id=None
        completed=False
        for key,future in list(self._region_futures.items()):
            if future.done():
                try: self._region_cache[key]=future.result()
                except Exception: pass
                self._region_futures.pop(key,None)
                completed=True
        pending_entry=self._pending_local_entry
        entered_local=False
        if pending_entry:
            ex,ey,ename=pending_entry
            entry_key=(ex,ey)
            if entry_key in self._region_cache:
                self._pending_local_entry=None
                self._finish_enter_local(ex,ey,self._region_cache[entry_key])
                entered_local=True
            elif entry_key not in self._region_futures:
                self._pending_local_entry=None
                self.status.set("Could not prepare that local area. Try entering it again.")
        if completed and not entered_local and self.view=="local" and self.mode=="play" and self.map_data.get("generated"):
            # Keep the active 3x3 neighborhood plus a small reserve; old regions
            # remain safely persisted on disk and can be loaded again later.
            cx,cy=self.local_origin
            for key in list(self._region_cache):
                if max(abs(key[0]-cx),abs(key[1]-cy))>2:
                    self._region_cache.pop(key,None)
            self._redraw_local_viewport(force=True)
        pending=self._pending_region_transition
        if pending:
            dx,dy=pending; target=(self.local_origin[0]+dx,self.local_origin[1]+dy)
            if target in self._region_cache:
                self._pending_region_transition=None
                self._transition_generated_region(dx,dy)
        if self._region_futures:
            self._schedule_region_poll()

    WATER_SURFACE_TILES=("water_river","water_lake","water_pond","water","deep_water","waterfall")
    UNDERWATER_COLORS={"ocean_floor":"#93c5fd","lake_floor":"#d6c7a1","riverbed":"#d1d5db",
                       "underwater_rock":"#cbd5e1","underwater_plant":"#4ade80"}

    _ramp_index_cache={}

    @classmethod
    def _ramp_index(cls,map_data):
        """Return {cell: connected cells}, built once per ramp_edges object.

        ramp_edges must be replaced, not edited in place, for changes to be seen.
        """
        edges=map_data.get("ramp_edges") or ()
        cached=cls._ramp_index_cache.get(id(edges))
        if cached is not None and cached[0] is edges:
            return cached[1]
        index={}
        for edge in edges:
            try:
                a=(int(edge[0][0]),int(edge[0][1])); b=(int(edge[1][0]),int(edge[1][1]))
            except (TypeError,ValueError,IndexError,KeyError):
                continue
            index.setdefault(a,set()).add(b); index.setdefault(b,set()).add(a)
        if len(cls._ramp_index_cache)>=32:
            cls._ramp_index_cache.clear()
        cls._ramp_index_cache[id(edges)]=(edges,index)
        return index

    @classmethod
    def _ramp_glyph_for_cell(cls, map_data, x, y):
        """Return ▲ on the lower end and ▼ on the higher end of ramp edges."""
        elevation=map_data.get("elevation", [])
        if not elevation or not (0 <= y < len(elevation) and 0 <= x < len(elevation[y])):
            return None
        here=int(elevation[y][x])
        has_up=False; has_down=False
        for other in cls._ramp_index(map_data).get((x,y),()):
            try:
                other_elev=int(elevation[other[1]][other[0]])
                if other_elev>here: has_up=True
                elif other_elev<here: has_down=True
            except (TypeError,ValueError,IndexError):
                continue
        if has_up: return "▲"
        if has_down: return "▼"
        return None

    def _region_map_for_composite_cell(self, gx, gy, width, height):
        """Resolve a tile in the 3x3 stitched region view."""
        rx,ry=gx//width-1,gy//height-1
        wx,wy=self.local_origin[0]+rx,self.local_origin[1]+ry
        data=self._region_cache.get((wx,wy))
        if data is None:
            return "grass", None
        lx,ly=gx%width,gy%height
        if ly>=data["height"] or lx>=data["width"]:
            return "grass", None
        return data["tiles"][ly][lx], (data,lx,ly)

    def _hidden_underwater(self,data,ent):
        """Things standing on dry land cannot be seen while submerged."""
        if self.player_depth<=0: return False
        x,y=int(ent.get("x",0)),int(ent.get("y",0))
        tiles=data.get("tiles",[])
        return not (0<=y<len(tiles) and 0<=x<len(tiles[y]) and tiles[y][x] in self.WATER_SURFACE_TILES)

    def _underwater_color(self,tile,color,floor_depth):
        """Darken the floor as it gets deeper so slopes and bumps are visible."""
        base=self.UNDERWATER_COLORS.get(tile,color)
        keep=1.0-0.65*min(1.0,max(0,floor_depth-1)/30.0)
        return "#"+"".join(f"{int(int(base[i:i+2],16)*keep+deep*(1-keep)):02x}" for i,deep in ((1,8),(3,30),(5,60)))

    def _apply_altitude_haze(self):
        """Apply blue underwater or pale high-altitude haze without moving cloud sprites."""
        if not hasattr(self,"canvas"):
            return
        underwater=self.mode=="play" and self.player_depth>0
        altitude=self.mode=="play" and not underwater and self.player_elevation>=30
        if not underwater and not altitude:
            if self._haze_signature is not None:
                self.canvas.delete("environment_haze"); self._haze_signature=None
            return
        if underwater:
            level=int(self.player_depth); fill="#003b5c"
            stipple="gray25" if level<=2 else ("gray50" if level<=5 else "gray75")
            tag="underwater_haze"
        else:
            level=int(self.player_elevation); fill="#dbe7ef"
            stipple="gray25" if level<34 else ("gray50" if level<38 else "gray75")
            tag="altitude_haze"
        left=self.canvas.canvasx(0); top=self.canvas.canvasy(0)
        width=max(1,self.canvas.winfo_width()); height=max(1,self.canvas.winfo_height())
        signature=(tag,level,stipple,round(left),round(top),width,height,id(self.canvas))
        if signature==self._haze_signature and self.canvas.find_withtag("environment_haze"):
            return
        self.canvas.delete("environment_haze")
        self.canvas.create_rectangle(left,top,left+width,top+height,fill=fill,stipple=stipple,outline="",tags=("environment_haze",tag))
        # Underwater tint goes behind the glyphs so floors and plants stay readable.
        if underwater: self.canvas.tag_lower("environment_haze")
        else: self.canvas.tag_raise("environment_haze")
        for actor_tag in ("local_view_entities","local_view_player","local_player_marker"):
            self.canvas.tag_raise(actor_tag)
        self._haze_signature=signature

    def _redraw_local_viewport(self, force=False):
        """Draw only the visible portion of a stitched 3x3 generated-world window."""
        if self.view!="local" or self.mode!="play" or not self.map_data.get("generated") or self.map_data.get("fixed_area_placeholder"):
            return False
        width,height=self.map_data["width"],self.map_data["height"]
        if force:
            self.canvas.delete("all")
            self._haze_signature=None
            self._viewport_tile_items.clear(); self._viewport_entity_items.clear(); self._viewport_marker_items=[]; self._viewport_bounds=None; self._viewport_water_items=[]
        if not self.canvas.find_withtag("local_view_title"):
            self.canvas.create_text(10,8,anchor="nw",text=f"EARTH / {self.map_data.get('name','Wilderness').upper()}",fill="#fbbf24",font=("Consolas",12,"bold"),tags=("local_view_title",))
        self.canvas.configure(scrollregion=(0,0,12+width*3*self.TILE_W+20,34+height*3*self.TILE_H+20))
        # Marker update also centers the camera and incrementally exposes edge tiles.
        self._update_local_player_marker()
        self._apply_altitude_haze()
        self._set_info(f"{self.map_data.get('name','Wilderness')}\nPlanet: Earth\nRegion: {self.local_origin[0]}, {self.local_origin[1]}\nMode: Seamless Exploration\nMap size: {width} × {height}\n\nArrow keys: move  |  Right-click: interact")
        return True

    def _ensure_local_viewport_tiles(self):
        """Incrementally add newly exposed terrain cells and skip unchanged view bounds."""
        started=time.perf_counter()
        try:
            return self._ensure_local_viewport_tiles_impl()
        finally:
            self._record_performance_sample("viewport", (time.perf_counter()-started)*1000.0)

    def _ensure_local_viewport_tiles_impl(self):
        if self.view!="local" or self.mode!="play" or not self.map_data.get("generated") or self.map_data.get("fixed_area_placeholder"):
            return
        width,height=self.map_data["width"],self.map_data["height"]
        left=max(0,int((self.canvas.canvasx(0)-12)//self.TILE_W)-2)
        top=max(0,int((self.canvas.canvasy(0)-34)//self.TILE_H)-2)
        right=min(width*3-1,int((self.canvas.canvasx(self.canvas.winfo_width())-12)//self.TILE_W)+2)
        bottom=min(height*3-1,int((self.canvas.canvasy(self.canvas.winfo_height())-34)//self.TILE_H)+2)
        bounds=(left,top,right,bottom)
        # Cached glyphs depend on these values as well as on the visible bounds.
        view_state=(int(self.player_elevation),int(self.player_depth),bool(self.flight_test_enabled))
        stale=getattr(self,"_force_elevation_redraw",False) or view_state!=getattr(self,"_viewport_view_state",None)
        if bounds==self._viewport_bounds and not stale:
            return
        self._viewport_view_state=view_state
        self._force_elevation_redraw=False
        keep=set()
        for gy in range(top,bottom+1):
            for gx in range(left,right+1):
                key=(gx,gy); keep.add(key)
                item=self._viewport_tile_items.get(key)
                if item is not None and not stale: continue
                tile,meta=self._region_map_for_composite_cell(gx,gy,width,height)
                underwater_cell=False
                hidden_by_elevation=False
                ramp_glyph=None
                if meta:
                    rdata,lx,ly=meta
                    elev=int(rdata.get("elevation",[[0]])[ly][lx]) if rdata.get("elevation") else 0
                    hidden_by_elevation=(self.mode=="play" and (elev>int(self.player_elevation) or (self.player_depth>0 and tile not in self.WATER_SURFACE_TILES)))
                    # Once submerged, every water cell shows its floor, shallows included.
                    if self.player_depth>0 and tile in self.WATER_SURFACE_TILES:
                        floor_rows=rdata.get("water_floor", [])
                        floor=floor_rows[ly][lx] if floor_rows and ly<len(floor_rows) and lx<len(floor_rows[ly]) else None
                        if not floor:
                            floor="ocean_floor" if tile in ("water","deep_water") else ("lake_floor" if tile in ("water_lake","water_pond") else "riverbed")
                        tile=floor; underwater_cell=True
                    if self.player_depth>0 and tile in ("ocean_floor","lake_floor","riverbed","underwater_rock","underwater_plant"):
                        underwater_cell=True
                    ramp_glyph=None if self.player_depth>0 else self._ramp_glyph_for_cell(rdata,lx,ly)
                elif self.player_depth>0:
                    hidden_by_elevation=True
                glyph,color,_=self.TILE_INFO.get(tile,self.TILE_INFO["grass"])
                if underwater_cell:
                    floor_depth=int(rdata.get("water_depth",[[0]])[ly][lx]) if meta else 0
                    color=self._underwater_color(tile,color,floor_depth)
                if meta and not underwater_cell and int(rdata.get("elevation",[[0]])[ly][lx])<int(self.player_elevation): color="#64748b"
                if hidden_by_elevation:
                    glyph=" "; color="#000000"
                elif ramp_glyph:
                    glyph=ramp_glyph; color="#e5e7eb"
                # Ramp markers below the viewer are hidden; only those at their own level show.
                if meta and glyph in ("▲","▼") and int(self.player_elevation)>elev:
                    glyph="."; color="#64748b"
                if item is None:
                    item=self.canvas.create_text(12+gx*self.TILE_W,34+gy*self.TILE_H,anchor="nw",text=glyph,fill=color,font=("Consolas",max(7,int(11*self._zoom)),"bold"),tags=("local_view_tiles",))
                    self._viewport_tile_items[key]=item
                else:
                    # Restyle in place so the item stays below the player and entities.
                    self.canvas.itemconfigure(item,text=glyph,fill=color)
        for key,item in list(self._viewport_tile_items.items()):
            if key not in keep:
                self.canvas.delete(item); self._viewport_tile_items.pop(key,None)
        # Rebuild a compact visible-water animation list only when the viewport changes.
        water_items=[]
        for (gx,gy),item in self._viewport_tile_items.items():
            tile,_meta=self._region_map_for_composite_cell(gx,gy,width,height)
            if tile in ("water_river","water_lake","water_pond","water","deep_water","waterfall"):
                water_items.append((item,tile,gx,gy))
        self._viewport_water_items=water_items
        # NPCs and objects are sparse; only maintain those inside the visible cache window.
        visible_entities=set()
        for ry in (-1,0,1):
            for rx in (-1,0,1):
                data=self._region_cache.get((self.local_origin[0]+rx,self.local_origin[1]+ry))
                if not data: continue
                for ent in data.get("entities",[]):
                    gx=(rx+1)*width+int(ent.get("x",0)); gy=(ry+1)*height+int(ent.get("y",0))
                    if self._hidden_underwater(data,ent): continue
                    if left<=gx<=right and top<=gy<=bottom:
                        ekey=(gx,gy,str(ent.get("name",ent.get("glyph","!"))))
                        visible_entities.add(ekey)
                        if ekey not in self._viewport_entity_items:
                            glyph=ent.get("glyph") or ("N" if ent.get("type")=="npc" else "!")
                            color="#f472b6" if ent.get("type")=="npc" else "#facc15"
                            self._viewport_entity_items[ekey]=self.canvas.create_text(12+gx*self.TILE_W,34+gy*self.TILE_H,anchor="nw",text=glyph,fill=color,font=("Consolas",11,"bold"),tags=("local_view_entities",))
        for key,item in list(self._viewport_entity_items.items()):
            if key not in visible_entities:
                self.canvas.delete(item); self._viewport_entity_items.pop(key,None)
        self._viewport_bounds=bounds

    def open_procedural_tile_editor(self):
        win=tk.Toplevel(self.win); win.title("Procedural Tile Editor"); win.transient(self.win); win.grab_set(); win.resizable(True,True)
        outer=ttk.Frame(win,padding=12); outer.pack(fill=tk.BOTH,expand=True)
        ttk.Label(outer,text="Configure procedural tile rules by planet and biome",font=("Segoe UI",12,"bold")).grid(row=0,column=0,columnspan=4,sticky="w",pady=(0,6))
        ttk.Label(outer,text="Planet").grid(row=1,column=0,sticky="w")
        planet=tk.StringVar(value="Earth"); planet_combo=ttk.Combobox(outer,textvariable=planet,values=["Earth","Namek","Vegeta","Yardrat","Cereal","Arlia","Kanassa","Meat","Vampa","Konats","Other"],state="normal",width=20)
        planet_combo.grid(row=1,column=1,sticky="ew",pady=2)
        ttk.Label(outer,text="Biome").grid(row=1,column=2,sticky="w")
        biome=tk.StringVar(value="Forest"); biome_combo=ttk.Combobox(outer,textvariable=biome,values=["All","Plains","Forest","Desert","Mountains","Ocean","City","Landmark","Alien / Exotic"],state="readonly",width=18)
        biome_combo.grid(row=1,column=3,sticky="ew",pady=2)
        ttk.Label(outer,text="Search tile catalog").grid(row=2,column=0,sticky="w")
        tile_search=tk.StringVar(value=""); ttk.Entry(outer,textvariable=tile_search).grid(row=2,column=1,columnspan=3,sticky="ew",pady=2)
        ttk.Label(outer,text="Tile").grid(row=3,column=0,sticky="w")
        tile=tk.StringVar(value="grass_light"); tile_combo=ttk.Combobox(outer,textvariable=tile,values=sorted(self.TILE_INFO),state="readonly",width=22)
        tile_combo.grid(row=3,column=1,columnspan=3,sticky="ew",pady=2)
        def filter_tiles(*_args):
            query=tile_search.get().strip().lower()
            matches=[key for key,info in self.TILE_INFO.items() if not query or query in key.lower() or query in str(info[2]).lower()]
            tile_combo.configure(values=matches)
            if tile.get() not in matches and matches: tile.set(matches[0])
        tile_search.trace_add("write",filter_tiles)

        ttk.Label(outer,text="Category").grid(row=4,column=0,sticky="w")
        category=tk.StringVar(value="Ground"); category_combo=ttk.Combobox(outer,textvariable=category,values=["Ground","Vegetation","Natural Detail","Water"],state="readonly",width=20)
        category_combo.grid(row=4,column=1,sticky="ew",pady=2)
        ttk.Label(outer,text="Frequency (%)").grid(row=4,column=2,sticky="w")
        frequency=tk.IntVar(value=12); ttk.Spinbox(outer,from_=0,to=100,textvariable=frequency,width=8).grid(row=4,column=3,sticky="w",pady=2)
        enabled=tk.BooleanVar(value=True); ttk.Checkbutton(outer,text="Enabled",variable=enabled).grid(row=5,column=0,columnspan=2,sticky="w")
        ttk.Label(outer,text="Placement behavior").grid(row=5,column=2,sticky="w")
        placement=tk.StringVar(value="Scattered"); placement_combo=ttk.Combobox(outer,textvariable=placement,values=["Scattered","Grouped","Clustered","Formation","Edge-based","Rare landmark"],state="readonly",width=18)
        placement_combo.grid(row=5,column=3,sticky="ew",pady=2)
        ttk.Label(outer,text="Minimum spacing (tiles)").grid(row=6,column=0,sticky="w")
        min_spacing=tk.IntVar(value=8); ttk.Spinbox(outer,from_=0,to=40,textvariable=min_spacing,width=8).grid(row=6,column=1,sticky="w")
        ttk.Label(outer,text="Cluster radius min / max").grid(row=6,column=2,sticky="w")
        radius_min=tk.IntVar(value=2); radius_max=tk.IntVar(value=4)
        radius_frame=ttk.Frame(outer); radius_frame.grid(row=6,column=3,sticky="w")
        ttk.Spinbox(radius_frame,from_=1,to=10,textvariable=radius_min,width=5).pack(side=tk.LEFT)
        ttk.Label(radius_frame,text="to").pack(side=tk.LEFT,padx=3)
        ttk.Spinbox(radius_frame,from_=1,to=12,textvariable=radius_max,width=5).pack(side=tk.LEFT)
        avoid_water=tk.BooleanVar(value=True); ttk.Checkbutton(outer,text="Avoid water tiles",variable=avoid_water).grid(row=7,column=0,columnspan=2,sticky="w")
        ttk.Label(outer,text="Tip: Scattered ignores cluster radius; Edge-based places near water.",foreground="#64748b").grid(row=7,column=2,columnspan=2,sticky="w")

        ttk.Separator(outer).grid(row=8,column=0,columnspan=4,sticky="ew",pady=7)
        ttk.Label(outer,text="Biome density profiles (0–200%)",font=("Segoe UI",10,"bold")).grid(row=9,column=0,columnspan=4,sticky="w")
        density_vars={key:tk.IntVar(value=value) for key,value in {"vegetation":75,"detail":45,"water":35}.items()}
        density_labels={"vegetation":"Vegetation density","detail":"Natural detail density","water":"Water feature density"}
        for ridx,key in enumerate(("vegetation","detail","water"),start=10):
            ttk.Label(outer,text=density_labels[key]).grid(row=ridx,column=0,sticky="w")
            ttk.Spinbox(outer,from_=0,to=200,increment=5,textvariable=density_vars[key],width=8).grid(row=ridx,column=1,sticky="w",pady=1)
            ttk.Label(outer,text="% of default",foreground="#64748b").grid(row=ridx,column=2,sticky="w")
        status=tk.StringVar(value="Select a rule below to edit it, or fill the fields and add a new rule.")
        ttk.Label(outer,textvariable=status,wraplength=650,foreground="#64748b").grid(row=15,column=0,columnspan=4,sticky="w",pady=6)
        listbox=tk.Listbox(outer,height=9,width=90,exportselection=False); listbox.grid(row=16,column=0,columnspan=4,sticky="nsew",pady=4)
        visible_entry_indices=[]; selected_entry_index=[None]

        def load_density_profile(*_args):
            profile=self._biome_density_profile(planet.get().strip() or "Earth",biome.get())
            for key,var in density_vars.items(): var.set(profile[key])
        def save_density_profile():
            pl=planet.get().strip() or "Earth"; b=biome.get()
            profile={key:max(0,min(200,int(var.get()))) for key,var in density_vars.items()}
            self.procedural_config.setdefault("density_profiles",{})[f"{pl}|{b}"]=profile
            try: self._save_procedural_config()
            except Exception as exc: messagebox.showerror("Save Failed",str(exc),parent=win); return
            status.set(f"Saved density profile for {pl} / {b}. Newly generated regions will use it.")
        ttk.Label(outer,text="Ramp frequency (% of eligible elevation edges)").grid(row=13,column=0,sticky="w",pady=(4,0))
        ramp_frequency=tk.IntVar(value=80)
        ttk.Spinbox(outer,from_=0,to=100,increment=5,textvariable=ramp_frequency,width=8).grid(row=13,column=1,sticky="w",pady=(4,0))
        def load_ramp_frequency(*_args):
            ramp_frequency.set(self._biome_ramp_frequency(planet.get().strip() or "Earth",biome.get()))
        def save_ramp_frequency():
            pl=planet.get().strip() or "Earth"; b=biome.get()
            value=max(0,min(100,int(ramp_frequency.get())))
            self.procedural_config.setdefault("ramp_profiles",{})[f"{pl}|{b}"]=value
            try: self._save_procedural_config()
            except Exception as exc: messagebox.showerror("Save Failed",str(exc),parent=win); return
            status.set(f"Saved {value}% ramp frequency for {pl} / {b}. Newly generated regions will use it.")
        ttk.Button(outer,text="Save Ramp Frequency",command=save_ramp_frequency).grid(row=13,column=2,columnspan=2,sticky="ew",pady=3)
        ttk.Button(outer,text="Save Biome Density Profile",command=save_density_profile).grid(row=14,column=0,columnspan=4,sticky="ew",pady=3)

        ttk.Label(outer,text="Fixed area permission").grid(row=17,column=0,sticky="w",pady=(8,0))
        fixed_name=tk.StringVar(value=next(iter(self.FIXED_LOCATIONS)))
        fixed_combo=ttk.Combobox(outer,textvariable=fixed_name,values=sorted(self.FIXED_LOCATIONS),state="readonly",width=22)
        fixed_combo.grid(row=17,column=1,sticky="ew",pady=(8,0))
        allow_fixed=tk.BooleanVar(value=False); ttk.Checkbutton(outer,text="Allow generator here",variable=allow_fixed).grid(row=17,column=2,columnspan=2,sticky="w",pady=(8,0))

        def refresh():
            listbox.delete(0,tk.END); visible_entry_indices.clear(); selected_entry_index[0]=None
            selected_planet=planet.get().strip().casefold(); selected_biome=biome.get().strip().casefold()
            for i,e in enumerate(self.procedural_config.get("entries",[])):
                ep=str(e.get("planet","Earth")).strip().casefold(); eb=str(e.get("biome","All")).strip().casefold()
                if ep not in (selected_planet,"all") or eb not in (selected_biome,"all"): continue
                visible_entry_indices.append(i)
                defaults=self._default_tile_placement(e.get("tile",""),e.get("category","Ground"))
                behavior=e.get("placement",defaults["placement"])
                listbox.insert(tk.END,f"{'ON' if e.get('enabled',True) else 'OFF'} | {e.get('category','Ground')} | {e.get('tile')} | {e.get('frequency',10)}% | {behavior}")
            if not visible_entry_indices: listbox.insert(tk.END,"No tile rules configured for this planet / biome.")
            allow_fixed.set(fixed_name.get() in self.procedural_config.get("fixed_area_overrides",[]))
        def load_selected_rule(_event=None):
            sel=listbox.curselection()
            if not sel or sel[0]>=len(visible_entry_indices): return
            idx=visible_entry_indices[sel[0]]; selected_entry_index[0]=idx; e=self.procedural_config["entries"][idx]
            defaults=self._default_tile_placement(e.get("tile",""),e.get("category","Ground"))
            tile.set(e.get("tile","grass_light")); category.set(e.get("category","Ground")); frequency.set(int(e.get("frequency",10)))
            enabled.set(bool(e.get("enabled",True))); placement.set(e.get("placement",defaults["placement"]))
            min_spacing.set(int(e.get("min_spacing",defaults["min_spacing"])))
            radius_min.set(int(e.get("cluster_min",defaults["cluster_min"]))); radius_max.set(int(e.get("cluster_max",defaults["cluster_max"])))
            avoid_water.set(bool(e.get("avoid_water",defaults["avoid_water"])))
            status.set(f"Editing rule: {e.get('tile')} — change its settings, then click Save Selected Rule.")
        listbox.bind("<<ListboxSelect>>",load_selected_rule)

        def collect_rule():
            pl=planet.get().strip() or "Earth"; b=biome.get(); t=tile.get(); c=category.get()
            if t not in self.TILE_INFO: raise ValueError("Choose a valid tile.")
            if int(frequency.get())<0 or int(frequency.get())>100: raise ValueError("Frequency must be between 0 and 100.")
            if c=="Water" and t not in ("water","deep_water","water_river","water_lake","water_pond"):
                raise ValueError("Choose a water tile for the Water category.")
            ground_tiles=("grass","grass_light","grass_dark","grass_patchy","grass_overgrown","grass_dry","dirt","dirt_muddy","dirt_red","gravel","rocky_ground","sand","sand_pale","sand_red","shore_sand","shore_pebbles","dirt_road","road")
            if c=="Ground" and t not in ground_tiles: raise ValueError("Choose a walkable ground tile for the Ground category.")
            if c=="Vegetation" and not (t in ("tree","forest","pine_tree","autumn_tree") or t.startswith("bush_")):
                raise ValueError("Choose a tree or bush tile for the Vegetation category.")
            rmin=max(1,min(10,int(radius_min.get()))); rmax=max(rmin,min(12,int(radius_max.get())))
            return {"planet":pl,"biome":b,"tile":t,"category":c,"frequency":int(frequency.get()),"enabled":bool(enabled.get()),
                    "placement":placement.get(),"min_spacing":max(0,min(40,int(min_spacing.get()))),
                    "cluster_min":rmin,"cluster_max":rmax,"avoid_water":bool(avoid_water.get())}
        def persist(message):
            try: self._save_procedural_config()
            except Exception as exc: messagebox.showerror("Save Failed",str(exc),parent=win); return False
            refresh(); status.set(message+" Existing generated maps are unchanged; newly generated regions use this rule.")
            return True
        def add_entry():
            try: entry=collect_rule()
            except Exception as exc: messagebox.showwarning("Invalid Tile Rule",str(exc),parent=win); return
            self.procedural_config.setdefault("entries",[]).append(entry)
            persist(f"Added {entry['tile']} to {entry['planet']} / {entry['biome']}.")
        def save_selected_rule():
            idx=selected_entry_index[0]
            if idx is None or idx>=len(self.procedural_config.get("entries",[])):
                messagebox.showinfo("Edit Tile Rule","Select an existing rule in the list first.",parent=win); return
            try: entry=collect_rule()
            except Exception as exc: messagebox.showwarning("Invalid Tile Rule",str(exc),parent=win); return
            self.procedural_config["entries"][idx]=entry
            if persist(f"Updated {entry['tile']}."):
                selected_entry_index[0]=idx
        def remove_entry():
            sel=listbox.curselection()
            if not sel or sel[0]>=len(visible_entry_indices): return
            idx=visible_entry_indices[sel[0]]; self.procedural_config["entries"].pop(idx)
            persist("Removed selected tile rule.")
        def toggle_entry():
            sel=listbox.curselection()
            if not sel or sel[0]>=len(visible_entry_indices): return
            idx=visible_entry_indices[sel[0]]; e=self.procedural_config["entries"][idx]
            e["enabled"]=not bool(e.get("enabled",True)); persist(f"{'Enabled' if e['enabled'] else 'Disabled'} {e.get('tile')}.")
        def sync_fixed_permission(_event=None): allow_fixed.set(fixed_name.get() in self.procedural_config.get("fixed_area_overrides",[]))
        fixed_combo.bind("<<ComboboxSelected>>",sync_fixed_permission)
        def toggle_fixed():
            name=fixed_name.get(); overrides=self.procedural_config.setdefault("fixed_area_overrides",[])
            if allow_fixed.get() and name not in overrides: overrides.append(name)
            elif not allow_fixed.get() and name in overrides: overrides.remove(name)
            self._save_procedural_config(); status.set(("Procedural generation enabled" if allow_fixed.get() else "Handcrafted-map protection restored")+f" for {name}.")
        buttons=ttk.Frame(outer); buttons.grid(row=18,column=0,columnspan=4,sticky="ew",pady=5)
        ttk.Button(buttons,text="Add New Rule",command=add_entry).pack(side=tk.LEFT)
        ttk.Button(buttons,text="Save Selected Rule",command=save_selected_rule).pack(side=tk.LEFT,padx=4)
        ttk.Button(buttons,text="Toggle Selected",command=toggle_entry).pack(side=tk.LEFT,padx=4)
        ttk.Button(buttons,text="Remove Selected",command=remove_entry).pack(side=tk.LEFT)
        ttk.Button(buttons,text="Apply Fixed-Area Permission",command=toggle_fixed).pack(side=tk.LEFT,padx=4)
        ttk.Button(buttons,text="Close",command=win.destroy).pack(side=tk.RIGHT)
        planet_combo.bind("<<ComboboxSelected>>",lambda _e:(refresh(),load_density_profile(),load_ramp_frequency()))
        biome_combo.bind("<<ComboboxSelected>>",lambda _e:(refresh(),load_density_profile(),load_ramp_frequency()))
        refresh(); load_density_profile(); load_ramp_frequency()
        outer.columnconfigure(1,weight=1); outer.columnconfigure(3,weight=1); outer.rowconfigure(16,weight=1)
        win.geometry("760x850")

    def show_local(self):
        self.enter_local()

    def show_editor(self):
        if self.view!="local":
            self.map_data=self._blank_map(); self.view="local"
        self.mode="editor"; self.world_editing=False
        self._ensure_map_layers(self.map_data); self._compose_map_layers()
        self.status.set("MAP MAKER — paint independently on six layers, place/configure entities, set spawn, resize and save templates."); self._redraw(); self.canvas.focus_set()

    @staticmethod
    def _slug(value):
        return re.sub(r"[^a-z0-9]+", "_", str(value).lower()).strip("_") or "map"

    def _available_maps(self):
        maps={}
        if self.map_path.exists():
            for path in self.map_path.glob("*.json"):
                try:
                    data=json.loads(path.read_text(encoding="utf-8"))
                    maps[path.stem]={"path":path,"name":data.get("name",path.stem.replace("_"," ").title()),"data":data}
                except Exception:
                    continue
        current_id=self.map_data.get("map_id") or self._slug(self.map_data.get("name","current_map"))
        maps.setdefault(current_id,{"path":None,"name":self.map_data.get("name",current_id),"data":self.map_data})
        return maps

    def _named_spawns(self, data):
        points=dict(data.get("spawn_points") or {})
        sp=data.get("spawn") or {"x":1,"y":1}
        points.setdefault("default",{"x":int(sp.get("x",1)),"y":int(sp.get("y",1))})
        return points

    def create_interior_map(self):
        """Create and save a dedicated, independently managed interior map."""
        name=simpledialog.askstring("Create Interior Map","Interior name (for example, Capsule Corp Lobby):",parent=self.win)
        if not name or not name.strip(): return
        name=name.strip()
        safe=self._slug(name)
        path=self.map_path/(safe+".json")
        if path.exists():
            if not messagebox.askyesno("Interior Already Exists",f"An interior named '{name}' already exists. Open and edit it instead?",parent=self.win): return
            try:
                data=self._read_map_template(path)
                data["map_type"]="interior"; data["is_interior"]=True
                self.map_data=data; self.view="local"; self.mode="editor"
                sp=data.get("spawn",{"x":1,"y":1}); self.player=[int(sp.get("x",1)),int(sp.get("y",1))]
                self._redraw(); self.status.set(f"Editing interior: {name}")
            except Exception as exc: messagebox.showerror("Interior Load Failed",str(exc),parent=self.win)
            return
        width=simpledialog.askinteger("Interior Size","Width (5–200 tiles):",initialvalue=24,minvalue=5,maxvalue=200,parent=self.win)
        if width is None: return
        height=simpledialog.askinteger("Interior Size","Height (5–200 tiles):",initialvalue=18,minvalue=5,maxvalue=200,parent=self.win)
        if height is None: return
        # A complete starter room: walkable floor, solid perimeter, and a centered exit.
        tiles=[["floor_plain" for _ in range(width)] for _ in range(height)]
        for x in range(width): tiles[0][x]="wall_brick_gray"; tiles[height-1][x]="wall_brick_gray"
        for y in range(height): tiles[y][0]="wall_brick_gray"; tiles[y][width-1]="wall_brick_gray"
        door_x=width//2; door_y=height-1
        tiles[door_y][door_x]="door"
        spawn={"x":door_x,"y":height-2}
        data={"name":name,"map_id":safe,"map_type":"interior","is_interior":True,
              "planet":"Earth","width":width,"height":height,"tiles":tiles,
              "entities":[{"type":"door","name":"Exit","x":door_x,"y":door_y,
                           "interaction":"door","glyph":"+","door_role":"return"}],
              "spawn":dict(spawn),"spawn_points":{"default":dict(spawn),"entrance":dict(spawn)}}
        try:
            self.map_path.mkdir(parents=True,exist_ok=True)
            path.write_text(json.dumps(data,indent=2),encoding="utf-8")
            self.map_data=data; self.player=[spawn["x"],spawn["y"]]
            self.view="local"; self.mode="editor"; self._placement_mode=None
            self.status.set(f"Created interior '{name}'. Paint and decorate it, then save changes. The Exit door returns through the entrance connection.")
            self._redraw(); self.canvas.focus_set()
        except Exception as exc:
            messagebox.showerror("Interior Creation Failed",str(exc),parent=self.win)

    def open_interior_map(self):
        """Browse only dedicated interior templates, without mixing in outdoor maps."""
        interiors=[]
        if self.map_path.exists():
            for path in sorted(self.map_path.glob("*.json")):
                try:
                    data=json.loads(path.read_text(encoding="utf-8"))
                    if data.get("map_type")=="interior" or data.get("is_interior"):
                        interiors.append((path,data))
                except Exception:
                    continue
        if not interiors:
            messagebox.showinfo("Interior Maps","No interior maps have been created yet. Choose Create Interior Map to make your first one.",parent=self.win)
            return
        win=tk.Toplevel(self.win); win.title("Open Interior Map"); win.transient(self.win); win.grab_set(); win.geometry("430x360")
        outer=ttk.Frame(win,padding=12); outer.pack(fill=tk.BOTH,expand=True)
        ttk.Label(outer,text="Saved Interior Maps",font=("Segoe UI",12,"bold")).pack(anchor=tk.W,pady=(0,8))
        lb=tk.Listbox(outer,height=12,exportselection=False); lb.pack(fill=tk.BOTH,expand=True)
        for path,data in interiors: lb.insert(tk.END,f"{data.get('name',path.stem)}  ({data.get('width')}×{data.get('height')})")
        lb.selection_set(0)
        def open_selected(_event=None):
            sel=lb.curselection()
            if not sel: return
            path,data=interiors[sel[0]]
            try:
                self.map_data=self._read_map_template(path)
                sp=self.map_data.get("spawn",{"x":1,"y":1})
                self.player=[int(sp.get("x",1)),int(sp.get("y",1))]
                self.view="local"; self.mode="editor"; self._placement_mode=None
                self.status.set(f"Editing interior: {self.map_data.get('name',path.stem)}")
                self._redraw(); self.canvas.focus_set(); win.destroy()
            except Exception as exc: messagebox.showerror("Interior Load Failed",str(exc),parent=win)
        row=ttk.Frame(outer); row.pack(fill=tk.X,pady=(8,0))
        ttk.Button(row,text="Open for Editing",command=open_selected).pack(side=tk.RIGHT)
        ttk.Button(row,text="Cancel",command=win.destroy).pack(side=tk.RIGHT,padx=6)
        lb.bind("<Double-Button-1>",open_selected)

    def open_door_connections(self):
        doors=[e for e in self.map_data.get("entities",[]) if e.get("interaction")=="door" or e.get("type")=="door"]
        if not doors:
            messagebox.showinfo("Door Connections","Place an entity with Interaction Type set to 'door' first. You can also place a Door tile, then use Place / Configure Entity on that tile in the next step.",parent=self.win)
            return
        maps=self._available_maps()
        win=tk.Toplevel(self.win); win.title("Door Connections"); win.transient(self.win); win.grab_set(); win.geometry("510x440")
        outer=ttk.Frame(win,padding=12); outer.pack(fill=tk.BOTH,expand=True)
        ttk.Label(outer,text="Configure a two-way map doorway",font=("Segoe UI",12,"bold")).pack(anchor=tk.W,pady=(0,8))
        selected=tk.StringVar(value=doors[0].get("name","Door")); dest=tk.StringVar(); spawn=tk.StringVar(value="default")
        ttk.Label(outer,text="Door on this map").pack(anchor=tk.W)
        door_cb=ttk.Combobox(outer,state="readonly",textvariable=selected,values=[e.get("name","Door") for e in doors]); door_cb.pack(fill=tk.X,pady=4)
        ttk.Label(outer,text="Destination map").pack(anchor=tk.W,pady=(8,0))
        map_ids=list(maps.keys()); dest_cb=ttk.Combobox(outer,state="readonly",textvariable=dest,values=[f"{k} — {maps[k]['name']}" for k in map_ids]); dest_cb.pack(fill=tk.X,pady=4)
        ttk.Label(outer,text="Destination spawn point").pack(anchor=tk.W,pady=(8,0))
        spawn_cb=ttk.Combobox(outer,state="readonly",textvariable=spawn,values=["default"]); spawn_cb.pack(fill=tk.X,pady=4)
        ttk.Label(outer,text="Named spawn points are configured on the destination map. Create a named spawn below or use its default spawn.",wraplength=460,foreground="#64748b").pack(anchor=tk.W,pady=6)
        def refresh_spawns(*_):
            raw=dest.get().split(" — ",1)[0]
            if raw in maps: spawn_cb.configure(values=list(self._named_spawns(maps[raw]["data"]).keys()))
        dest_cb.bind("<<ComboboxSelected>>",refresh_spawns)
        current=doors[0]
        if current.get("destination_map") in maps:
            dest.set(f"{current['destination_map']} — {maps[current['destination_map']]['name']}"); refresh_spawns(); spawn.set(current.get("destination_spawn","default"))
        def choose_door(*_):
            e=next((e for e in doors if e.get("name")==selected.get()),doors[0])
            if e.get("destination_map") in maps:
                dest.set(f"{e['destination_map']} — {maps[e['destination_map']]['name']}"); refresh_spawns(); spawn.set(e.get("destination_spawn","default"))
        door_cb.bind("<<ComboboxSelected>>",choose_door)
        def save_connection():
            e=next((e for e in doors if e.get("name")==selected.get()),None)
            raw=dest.get().split(" — ",1)[0]
            if not e or raw not in maps:
                messagebox.showerror("Door Connections","Choose a valid door and destination map.",parent=win); return
            available=self._named_spawns(maps[raw]["data"])
            if spawn.get() not in available:
                messagebox.showerror("Door Connections","That destination spawn point does not exist.",parent=win); return
            e["destination_map"]=raw; e["destination_spawn"]=spawn.get()
            e["destination_map_name"]=maps[raw]["name"]
            self._redraw(); self.status.set(f"Connected {e.get('name','Door')} → {raw}:{spawn.get()}. Save this map template to keep the connection."); win.destroy()
        def add_spawn():
            raw=dest.get().split(" — ",1)[0]
            if raw not in maps:
                messagebox.showerror("Spawn Point","Choose a destination map first.",parent=win); return
            name=simpledialog.askstring("Named Spawn Point","Name for this destination spawn point:",parent=win)
            if not name: return
            data=maps[raw]["data"]
            px=simpledialog.askinteger("Spawn X","Tile X coordinate:",initialvalue=int(data.get("spawn",{}).get("x",1)),minvalue=0,maxvalue=int(data["width"])-1,parent=win)
            if px is None: return
            py=simpledialog.askinteger("Spawn Y","Tile Y coordinate:",initialvalue=int(data.get("spawn",{}).get("y",1)),minvalue=0,maxvalue=int(data["height"])-1,parent=win)
            if py is None: return
            if data["tiles"][py][px] in ("wall","wall_brick_red","wall_brick_dark","wall_brick_light","wall_brick_gray","wall_brick_white","wall_brick_moss","wall_wood_plank","wall_wood_dark","wall_wood_painted","wall_wood_log","wall_wood_panel","wall_concrete","wall_concrete_yellow","wall_concrete_red","wall_concrete_brown","wall_concrete_blue","wall_concrete_purple","void","wall_concrete_dark","wall_concrete_rough","wall_concrete_reinforced","wall_concrete_block","wall_brick_tan","wall_brick_brown","wall_brick_blue","wall_brick_black","wall_brick_pattern","wall_wood_cedar","wall_wood_white","wall_wood_red","wall_wood_bamboo","wall_wood_shingle","wall_concrete_white","wall_concrete_tan","wall_concrete_cracked","wall_concrete_brutalist","wall_stone_masonry","wall_stone_cobble","wall_metal_industrial","wall_glass_frosted","wall_glass_dark","furniture_chair_wood","furniture_chair_modern","furniture_chair_office","furniture_chair_dining","furniture_chair_folding","furniture_chair_cushioned","furniture_bench","furniture_desk_wood","furniture_desk_executive","furniture_desk_computer","furniture_desk_school","furniture_desk_corner","furniture_stool","furniture_armchair","furniture_sofa","furniture_loveseat","furniture_table_wood","furniture_table_round","furniture_table_glass","furniture_desk","furniture_counter","furniture_reception","furniture_bed_single","furniture_bed_double","furniture_bunk_bed","furniture_cabinet","furniture_bookshelf","furniture_wardrobe","furniture_shelf","furniture_fridge","furniture_stove","furniture_sink","furniture_tv","furniture_computer","furniture_arcade","furniture_potted_plant","furniture_lamp","furniture_fireplace","furniture_vending","furniture_locker","furniture_training_bag","furniture_capsule_pod","bush_green","bush_dark","bush_flowering","bush_berry","bush_round","bush_tropical","display_armor_saiyan_classic","display_armor_saiyan_elite","display_armor_saiyan_blue","display_armor_saiyan_black","display_armor_frieza_force","display_armor_saiyan_royal","display_gi_turtle_orange","display_gi_turtle_blue","display_gi_crane_red","display_gi_purple","display_gi_black","display_gi_white","display_mannequin","display_mannequin_male","display_mannequin_female","display_mannequin_saiyan_classic","display_mannequin_saiyan_elite","display_mannequin_saiyan_blue","display_mannequin_saiyan_royal","display_mannequin_gi_orange","display_mannequin_gi_blue","display_mannequin_gi_red","display_mannequin_gi_purple","display_scouter_red","display_scouter_green","display_scouter_blue","display_scouter_yellow","display_scouter_purple","display_scouter_white","furniture_shelf_metal","furniture_shelf_wood","furniture_shelf_glass","furniture_shelf_wall_long","furniture_shelf_armory","furniture_shelf_retail","water","deep_water","water_river","water_lake","water_pond","mountain","boulder","pine_tree","autumn_tree","lava"):
                messagebox.showerror("Spawn Point","Choose a walkable tile.",parent=win); return
            data.setdefault("spawn_points",{})[self._slug(name)]={"x":px,"y":py}
            if maps[raw]["path"]: maps[raw]["path"].write_text(json.dumps(data,indent=2),encoding="utf-8")
            else: messagebox.showinfo("Spawn Point","Save the destination map template to persist this spawn point.",parent=win)
            refresh_spawns(); spawn.set(self._slug(name))
        row=ttk.Frame(outer); row.pack(fill=tk.X,pady=(8,0))
        ttk.Button(row,text="Add Named Spawn",command=add_spawn).pack(side=tk.LEFT)
        ttk.Button(row,text="Save Door Connection",command=save_connection).pack(side=tk.RIGHT)
        ttk.Button(row,text="Cancel",command=win.destroy).pack(side=tk.RIGHT,padx=5)

    def _transition_to_map(self, door):
        target_id=door.get("destination_map")
        maps=self._available_maps(); target=maps.get(target_id)
        if not target:
            messagebox.showerror("Door Transition",f"Destination map '{target_id}' could not be found. Save or create that map template first.",parent=self.win); return
        try:
            data=json.loads(target["path"].read_text(encoding="utf-8")) if target["path"] else dict(target["data"])
            points=self._named_spawns(data); spawn=points.get(door.get("destination_spawn","default"),points.get("default",data.get("spawn",{"x":1,"y":1})))
            sx,sy=int(spawn["x"]),int(spawn["y"])
            if not (0<=sx<int(data["width"]) and 0<=sy<int(data["height"])): raise ValueError("Destination spawn is outside the map.")
            if data["tiles"][sy][sx] in ("wall","wall_brick_red","wall_brick_dark","wall_brick_light","wall_brick_gray","wall_brick_white","wall_brick_moss","wall_wood_plank","wall_wood_dark","wall_wood_painted","wall_wood_log","wall_wood_panel","wall_concrete","wall_concrete_yellow","wall_concrete_red","wall_concrete_brown","wall_concrete_blue","wall_concrete_purple","void","wall_concrete_dark","wall_concrete_rough","wall_concrete_reinforced","wall_concrete_block","wall_brick_tan","wall_brick_brown","wall_brick_blue","wall_brick_black","wall_brick_pattern","wall_wood_cedar","wall_wood_white","wall_wood_red","wall_wood_bamboo","wall_wood_shingle","wall_concrete_white","wall_concrete_tan","wall_concrete_cracked","wall_concrete_brutalist","wall_stone_masonry","wall_stone_cobble","wall_metal_industrial","wall_glass_frosted","wall_glass_dark","furniture_chair_wood","furniture_chair_modern","furniture_chair_office","furniture_chair_dining","furniture_chair_folding","furniture_chair_cushioned","furniture_bench","furniture_desk_wood","furniture_desk_executive","furniture_desk_computer","furniture_desk_school","furniture_desk_corner","furniture_stool","furniture_armchair","furniture_sofa","furniture_loveseat","furniture_table_wood","furniture_table_round","furniture_table_glass","furniture_desk","furniture_counter","furniture_reception","furniture_bed_single","furniture_bed_double","furniture_bunk_bed","furniture_cabinet","furniture_bookshelf","furniture_wardrobe","furniture_shelf","furniture_fridge","furniture_stove","furniture_sink","furniture_tv","furniture_computer","furniture_arcade","furniture_potted_plant","furniture_lamp","furniture_fireplace","furniture_vending","furniture_locker","furniture_training_bag","furniture_capsule_pod","bush_green","bush_dark","bush_flowering","bush_berry","bush_round","bush_tropical","display_armor_saiyan_classic","display_armor_saiyan_elite","display_armor_saiyan_blue","display_armor_saiyan_black","display_armor_frieza_force","display_armor_saiyan_royal","display_gi_turtle_orange","display_gi_turtle_blue","display_gi_crane_red","display_gi_purple","display_gi_black","display_gi_white","display_mannequin","display_mannequin_male","display_mannequin_female","display_mannequin_saiyan_classic","display_mannequin_saiyan_elite","display_mannequin_saiyan_blue","display_mannequin_saiyan_royal","display_mannequin_gi_orange","display_mannequin_gi_blue","display_mannequin_gi_red","display_mannequin_gi_purple","display_scouter_red","display_scouter_green","display_scouter_blue","display_scouter_yellow","display_scouter_purple","display_scouter_white","furniture_shelf_metal","furniture_shelf_wood","furniture_shelf_glass","furniture_shelf_wall_long","furniture_shelf_armory","furniture_shelf_retail","water","deep_water","water_river","water_lake","water_pond","mountain","boulder","pine_tree","autumn_tree","lava"): raise ValueError("Destination spawn is blocked by an impassable tile.")
            self._map_return_stack.append({"map_id":self.map_data.get("map_id") or self._slug(self.map_data.get("name","map")),"map_data":self.map_data,"position":list(self.player)})
            self.map_data=data; self._ensure_map_layers(self.map_data); self.player=[sx,sy]
            self.player_elevation=int(self.map_data["elevation"][sy][sx]); self.player_depth=0
            self.view="local"; self.mode="play"
            self.status.set(f"Entered {data.get('name',target_id)} at spawn '{door.get('destination_spawn','default')}'. Use the return door to go back."); self._redraw()
        except Exception as exc: messagebox.showerror("Door Transition Failed",str(exc),parent=self.win)

    def _push_undo(self):
        try:
            self._undo_stack.append(json.dumps(self.map_data,ensure_ascii=False))
            if len(self._undo_stack)>80: self._undo_stack.pop(0)
            self._redo_stack.clear()
        except Exception: pass

    def undo(self):
        if not self._undo_stack: self.status.set("Nothing to undo."); return
        self._redo_stack.append(json.dumps(self.map_data,ensure_ascii=False))
        self.map_data=json.loads(self._undo_stack.pop()); self._redraw(); self.status.set("Undo complete.")

    def redo(self):
        if not self._redo_stack: self.status.set("Nothing to redo."); return
        self._undo_stack.append(json.dumps(self.map_data,ensure_ascii=False))
        self.map_data=json.loads(self._redo_stack.pop()); self._redraw(); self.status.set("Redo complete.")

    def _escape_editor(self):
        if self.view=="planet" and self.mode=="editor":
            self.show_planet(); return
        if self.view=="local" and self.mode=="play" and self._playtest_return:
            self.mode="editor"; self._playtest_return=False; self.status.set("Returned to Map Maker."); self._redraw()
        else: self.show_planet()

    def _tool_changed(self):
        tool=self.editor_tool.get()
        self._placement_mode=None; self._selection_anchor=None; self._selection=None; self._move_entity_index=None
        prompts={"Paint":"Paint the selected tile.","Bucket Fill":"Click a tile to flood-fill its connected region.","Eyedropper":"Click a tile to sample it into the tile catalog.","Select / Copy":"Drag a rectangle to select and copy map content.","Paste":"Click a destination tile to paste the copied selection.","Move Entity":"Click an entity, then click its destination.","Duplicate Entity":"Click an entity to duplicate it on an adjacent tile.","Rotate Entity":"Click an entity to rotate its facing.","Delete Entity":"Click an entity to delete it.","Set Spawn":"Click a tile to set the player spawn.","Place NPC":"Click a tile to place an NPC."}
        self.status.set(prompts.get(tool,"Ready."))

    def _refresh_tile_catalog(self):
        if not hasattr(self,"tool_cb"): return
        q=self.tile_search.get().strip().lower()
        values=[k for k,v in self.TILE_INFO.items() if not q or q in k.lower() or q in v[2].lower()]
        self.tool_cb.configure(values=values)
        if self.selected_tool.get() not in values and values: self.selected_tool.set(values[0])

    def _favorite_selected_tile(self):
        tile=self.selected_tool.get()
        if tile in self.favorites: self.favorites.remove(tile); self.status.set(f"Removed {tile} from favorites.")
        else: self.favorites.add(tile); self.status.set(f"Added {tile} to favorites.")

    def _show_favorite_tiles(self):
        choices=list(dict.fromkeys(list(sorted(self.favorites))+self.recent_tiles))
        if not choices: messagebox.showinfo("Favorite Tiles","No favorites or recently used tiles yet.",parent=self.win); return
        pick=simpledialog.askstring("Favorite / Recent Tiles","Choose a tile key:\n"+"\n".join(choices),initialvalue=choices[0],parent=self.win)
        if pick in choices: self.selected_tool.set(pick); self.tile_search.set(""); self.status.set(f"Selected {pick}.")

    def _change_zoom(self,delta):
        self._zoom=max(.5,min(2.5,self._zoom+delta)); self.TILE_W=max(6,int(12*self._zoom)); self.TILE_H=max(8,int(16*self._zoom)); self._redraw(); self.status.set(f"Map zoom: {self._zoom:.1f}×")

    def _toggle_grid_options(self):
        self.show_grid.set(not self.show_grid.get()); self.show_coords.set(False); self._redraw()
        self.status.set("Grid lines enabled." if self.show_grid.get() else "Grid lines hidden.")

    def _layer_options(self):
        win=tk.Toplevel(self.win); win.title("Layer Visibility"); win.transient(self.win); win.grab_set()
        ttk.Label(win,text="Toggle editor display layers",font=("Segoe UI",10,"bold")).pack(anchor=tk.W,padx=12,pady=8)
        ttk.Label(win,text="Layer stack (visibility / lock):").pack(anchor=tk.W,padx=12,pady=(8,2))
        lockrow=ttk.Frame(win); lockrow.pack(fill=tk.X,padx=12)
        for name in self.LAYER_NAMES:
            rr=ttk.Frame(lockrow); rr.pack(fill=tk.X)
            ttk.Checkbutton(rr,text=name,variable=self.layer_visible[name],command=self._redraw).pack(side=tk.LEFT)
            ttk.Checkbutton(rr,text="Locked",variable=self.layer_locked[name]).pack(side=tk.RIGHT)
        ttk.Button(win,text="Close",command=win.destroy).pack(fill=tk.X,padx=12,pady=10)

    def _tile_layer(self,tile):
        if tile.startswith("wall") or tile=="door" or tile in ("shop","home","hospital","restaurant","capsule","temple"): return "Structures"
        if tile.startswith(("furniture","display","sign")) or tile in ("lamp","flower","rubble"): return "Objects"
        if tile in ("tree","forest","pine_tree","autumn_tree","bush_green","bush_dark","bush_flowering","bush_berry","bush_round","bush_tropical"): return "Overhead"
        if tile in ("wildflowers","fern","reeds","fallen_log","boulder","rock","gravel","rocky_ground","shore_pebbles"): return "Ground Details"
        if any(k in tile for k in ("crack","marking","detail","stripe")): return "Ground Details"
        return "Ground"

    def _open_minimap(self):
        if self.view!="local": messagebox.showinfo("Minimap","Open a local map first.",parent=self.win); return
        win=tk.Toplevel(self.win); win.title("Map Minimap"); win.transient(self.win)
        c=tk.Canvas(win,width=520,height=300,bg="#111827",highlightthickness=0); c.pack(fill=tk.BOTH,expand=True)
        w,h=self.map_data["width"],self.map_data["height"]; sx=min(500/max(1,w),280/max(1,h)); ox=10; oy=10
        for y,row in enumerate(self.map_data["tiles"]):
            for x,tile in enumerate(row):
                _g,col,_d=self.TILE_INFO.get(tile,self.TILE_INFO["grass"]); c.create_rectangle(ox+x*sx,oy+y*sx,ox+(x+1)*sx,oy+(y+1)*sx,fill=col,outline="")
        for ent in self.map_data.get("entities",[]): c.create_rectangle(ox+int(ent["x"])*sx,oy+int(ent["y"])*sx,ox+(int(ent["x"])+1)*sx,oy+(int(ent["y"])+1)*sx,fill="#f472b6",outline="")
        sp=self.map_data.get("spawn",{}); c.create_oval(ox+int(sp.get("x",0))*sx,oy+int(sp.get("y",0))*sx,ox+(int(sp.get("x",0))+1)*sx,oy+(int(sp.get("y",0))+1)*sx,fill="#ffffff",outline="")

    def _connection_inspector(self):
        maps=self._available_maps(); rows=[]
        for ent in self.map_data.get("entities",[]):
            if ent.get("interaction")=="door" or ent.get("type")=="door":
                dest=ent.get("destination_map"); rows.append(f"{ent.get('name','Door')} @ ({ent.get('x')},{ent.get('y')}) → {dest or '[NOT CONNECTED]'} / spawn {ent.get('destination_spawn','default')}")
        msg="\n".join(rows) if rows else "No door entities found on this map."
        if rows:
            for ent in self.map_data.get("entities",[]):
                if ent.get("interaction")=="door" or ent.get("type")=="door":
                    dest=ent.get("destination_map")
                    if dest and dest not in maps: msg += f"\nWARNING: {ent.get('name','Door')} points to missing map '{dest}'."
        messagebox.showinfo("Map Connection Inspector",msg,parent=self.win)

    def _toggle_playtest(self):
        if self.view!="local": messagebox.showinfo("Playtest","Open a local map first.",parent=self.win); return
        if self.mode=="editor":
            self._playtest_return=True; self._placement_mode=None
            sp=self.map_data.get("spawn",{"x":self.map_data["width"]//2,"y":self.map_data["height"]//2})
            self.player=[int(sp.get("x",1)),int(sp.get("y",1))]
            self._ensure_map_layers(self.map_data)
            self.player_elevation=int(self.map_data["elevation"][self.player[1]][self.player[0]])
            self.player_depth=0; self.mode="play"; self.status.set("Playtest active. Move with arrow keys; PageUp / PageDown fly or dive; press Escape to return to the editor.")
        else:
            self.mode="editor"; self.status.set("Returned to Map Maker.")
        self._redraw()

    def _flood_fill(self,x,y):
        layer=self.active_layer.get()
        if layer=="Entities": self.status.set("Use entity placement tools for the Entities layer."); return
        if self.layer_locked[layer].get(): self.status.set(f"{layer} is locked."); return
        self._ensure_map_layers(self.map_data)
        grid=self.map_data["layers"][layer]
        old=grid[y][x]; new=self.selected_tool.get()
        if old==new: self.status.set("Fill skipped: selected tile already matches."); return
        self._push_undo(); w,h=self.map_data["width"],self.map_data["height"]; stack=[(x,y)]; seen=set(); changed=0
        while stack:
            cx,cy=stack.pop()
            if (cx,cy) in seen or not (0<=cx<w and 0<=cy<h) or grid[cy][cx]!=old: continue
            seen.add((cx,cy)); grid[cy][cx]=new; changed+=1
            stack.extend(((cx+1,cy),(cx-1,cy),(cx,cy+1),(cx,cy-1)))
        self._compose_map_layers(); self.status.set(f"Bucket-filled {changed} connected tile(s) on {layer} with {new}."); self._redraw()

    def _copy_selection(self,rect):
        x0,y0,x1,y1=rect; left,right=sorted((x0,x1)); top,bottom=sorted((y0,y1))
        self._ensure_map_layers(self.map_data)
        layer=self.active_layer.get()
        tiles=[[self.map_data["layers"][layer][yy][xx] if layer!="Entities" else None for xx in range(left,right+1)] for yy in range(top,bottom+1)]
        ents=[{**e,"x":int(e["x"])-left,"y":int(e["y"])-top} for e in self.map_data.get("entities",[]) if left<=int(e.get("x",-1))<=right and top<=int(e.get("y",-1))<=bottom]
        self._clipboard={"tiles":tiles,"entities":ents,"width":right-left+1,"height":bottom-top+1}
        self.status.set(f"Copied {self._clipboard['width']}×{self._clipboard['height']} selection with {len(ents)} entities. Choose Paste and click a destination.")
        self.editor_tool.set("Paste"); self._redraw()

    def _paste_selection(self,x,y):
        if not self._clipboard: self.status.set("Clipboard is empty. Select / Copy an area first."); return
        layer=self.active_layer.get()
        if layer=="Entities": self.status.set("Choose a tile layer before pasting map tiles."); return
        if self.layer_locked[layer].get(): self.status.set(f"{layer} is locked."); return
        self._push_undo(); self._ensure_map_layers(self.map_data); clip=self._clipboard; w,h=self.map_data["width"],self.map_data["height"]
        for yy,row in enumerate(clip["tiles"]):
            for xx,tile in enumerate(row):
                if tile is not None and 0<=x+xx<w and 0<=y+yy<h: self.map_data["layers"][layer][y+yy][x+xx]=tile
        self._compose_map_layers()
        for ent in clip["entities"]:
            ex,ey=x+int(ent["x"]),y+int(ent["y"])
            if 0<=ex<w and 0<=ey<h: self.map_data.setdefault("entities",[]).append({**ent,"x":ex,"y":ey})
        self.status.set("Pasted selection."); self._redraw()

    def _update_coordinate_status(self,event):
        if self.view == "planet":
            cell = self._world_cell_at(event)
            prefix = "World tile"
        else:
            cell = self._cell_at(event)
            prefix = "Map tile"
        self.coordinate_status.set(f"{prefix}: X {cell[0]}  Y {cell[1]}" if cell else "Tile: —, —")

    def _compose_map_layer_cells(self, cells):
        """Compose only touched coordinates instead of rebuilding the whole map."""
        layers = self.map_data["layers"]
        for x, y in set(cells):
            if not (0 <= x < self.map_data["width"] and 0 <= y < self.map_data["height"]):
                continue
            old_tile=self.map_data["tiles"][y][x]
            tile = "grass"
            for lname in self.LAYER_NAMES:
                candidate = layers[lname][y][x]
                if candidate is not None:
                    tile = candidate
            self.map_data["tiles"][y][x] = tile
            if "water_depth" in self.map_data and "water_floor" in self.map_data:
                if tile in ("water","deep_water","water_river","water_lake","water_pond","waterfall"):
                    if old_tile not in ("water","deep_water","water_river","water_lake","water_pond","waterfall") or int(self.map_data["water_depth"][y][x])<=0:
                        self.map_data["water_depth"][y][x]=self._default_water_depth(tile)
                    if old_tile not in ("water","deep_water","water_river","water_lake","water_pond","waterfall") or not self.map_data["water_floor"][y][x]:
                        self.map_data["water_floor"][y][x]="ocean_floor" if tile in ("water","deep_water") else ("lake_floor" if tile in ("water_lake","water_pond") else "riverbed")
                else:
                    self.map_data["water_depth"][y][x]=0
                    self.map_data["water_floor"][y][x]=None

    def _redraw_local_cells(self, cells):
        """Refresh only painted cells; existing overlays and markers stay in place."""
        if self.view != "local":
            return
        ox, oy = 12, 34
        for x, y in set(cells):
            if not (0 <= x < self.map_data["width"] and 0 <= y < self.map_data["height"]):
                continue
            tag = f"maptile_{x}_{y}"
            self.canvas.delete(tag)
            tile = self.map_data["tiles"][y][x]
            if self.mode == "editor":
                tile = None
                for lname in self.LAYER_NAMES:
                    candidate = self.map_data["layers"][lname][y][x]
                    if candidate is not None and self.layer_visible[lname].get():
                        tile = candidate
                tile = tile or "grass"
            glyph, color, _ = self.TILE_INFO.get(tile, self.TILE_INFO["grass"])
            self.canvas.create_text(ox+x*self.TILE_W, oy+y*self.TILE_H, anchor="nw", text=glyph, fill=color,
                                    font=("Consolas", max(7, int(11*self._zoom)), "bold"), tags=(tag, "map_tiles"))
            if self.mode == "editor" and self.show_grid.get():
                self.canvas.create_rectangle(ox+x*self.TILE_W, oy+y*self.TILE_H,
                    ox+(x+1)*self.TILE_W, oy+(y+1)*self.TILE_H, outline="#475569", width=1, tags=(tag, "map_tiles"))
            self.canvas.tag_lower(tag)

    def _center_local_camera(self):
        """Center the viewport without forcing a synchronous Tk layout pass."""
        if self.view!="local" or self.mode!="play" or not hasattr(self,"canvas"):
            return
        try:
            width=self.map_data["width"]; height=self.map_data["height"]
            stitched=bool(self.map_data.get("generated") and not self.map_data.get("fixed_area_placeholder"))
            map_w=12+(width*(3 if stitched else 1))*self.TILE_W+20
            map_h=34+(height*(3 if stitched else 1))*self.TILE_H+20
            gx=width+self.player[0] if stitched else self.player[0]
            gy=height+self.player[1] if stitched else self.player[1]
            px=12+(gx+0.5)*self.TILE_W; py=34+(gy+0.5)*self.TILE_H
            viewport_w=max(1,self.canvas.winfo_width()); viewport_h=max(1,self.canvas.winfo_height())
            max_x=max(0,map_w-viewport_w); max_y=max(0,map_h-viewport_h)
            left=min(max(0,px-viewport_w/2),max_x); top=min(max(0,py-viewport_h/2),max_y)
            current_left=self.canvas.canvasx(0); current_top=self.canvas.canvasy(0)
            if abs(current_left-left)>max(2,self.TILE_W*0.35):
                self.canvas.xview_moveto(left/max(1,map_w))
            if abs(current_top-top)>max(2,self.TILE_H*0.35):
                self.canvas.yview_moveto(top/max(1,map_h))
        except (tk.TclError,KeyError,IndexError,TypeError):
            pass

    def _cell_at(self,event):
        ox,oy=12,34; x=int((self.canvas.canvasx(event.x)-ox)//self.TILE_W); y=int((self.canvas.canvasy(event.y)-oy)//self.TILE_H)
        if 0<=x<self.map_data["width"] and 0<=y<self.map_data["height"]: return x,y
        return None

    def _redraw(self):
        started = time.perf_counter()
        try:
            return self._redraw_impl()
        finally:
            self._record_performance_sample("redraw", (time.perf_counter()-started)*1000.0)

    def _redraw_impl(self):
        if not hasattr(self,"canvas") or self.view!="local": return
        if self.mode=="play" and self.map_data.get("generated") and not self.map_data.get("fixed_area_placeholder"):
            self._redraw_local_viewport(force=False)
            return
        self._viewport_tile_items.clear(); self._viewport_entity_items.clear(); self._viewport_marker_items=[]
        self.canvas.delete("all"); self._haze_signature=None; ox,oy=12,34
        self._ensure_map_layers(self.map_data)
        self.canvas.create_text(10,8,anchor="nw",text=f"EARTH / {self.map_data.get('name','Local Map').upper()}"+("  [MAP MAKER]" if self.mode=="editor" else ""),fill="#fbbf24",font=("Consolas",12,"bold"))
        if self.mode=="editor": self._ensure_map_layers(self.map_data)
        for y,row in enumerate(self.map_data["tiles"]):
            for x,tile in enumerate(row):
                if self.mode=="editor":
                    visible_tile=None
                    for lname in self.LAYER_NAMES:
                        candidate=self.map_data["layers"][lname][y][x]
                        if candidate is not None and self.layer_visible[lname].get(): visible_tile=candidate
                    tile=visible_tile or "grass"
                if self.mode=="play":
                    elev=int(self.map_data["elevation"][y][x])
                    if elev>int(self.player_elevation) or (self.player_depth>0 and tile not in self.WATER_SURFACE_TILES): tile="void"
                    elif self.player_depth>0 and tile in self.WATER_SURFACE_TILES:
                        tile=self.map_data.get("water_floor",[["ocean_floor"]])[y][x] or "ocean_floor"
                glyph,color,_=self.TILE_INFO.get(tile,self.TILE_INFO["grass"])
                if self.mode=="play" and self.player_depth>0 and tile in ("ocean_floor","lake_floor","riverbed","underwater_rock","underwater_plant"):
                    color=self._underwater_color(tile,color,int(self.map_data["water_depth"][y][x]))
                underwater=self.mode=="play" and self.player_depth>0
                surface_water=self.map_data["tiles"][y][x] in self.WATER_SURFACE_TILES
                elev=int(self.map_data["elevation"][y][x]) if self.map_data.get("elevation") else 0
                if self.mode=="play" and (elev>int(self.player_elevation) or (underwater and not surface_water)):
                    glyph=" "; color="#000000"
                elif self.mode=="play" and not underwater:
                    ramp_glyph=self._ramp_glyph_for_cell(self.map_data,x,y)
                    if ramp_glyph:
                        glyph=ramp_glyph; color="#e5e7eb"
                if self.mode=="play" and not underwater and elev<int(self.player_elevation):
                    color="#64748b"
                    if glyph in ("▲","▼"): glyph="."
                self.canvas.create_text(ox+x*self.TILE_W,oy+y*self.TILE_H,anchor="nw",text=glyph,fill=color,font=("Consolas",max(7,int(11*self._zoom)),"bold"),tags=(f"maptile_{x}_{y}","map_tiles"))
                if self.mode=="editor" and elev>0:
                    self.canvas.create_text(ox+(x+0.68)*self.TILE_W,oy+y*self.TILE_H,text=str(elev),fill="#fef3c7",font=("Consolas",7,"bold"),tags=(f"elevation_{x}_{y}","elevation_markers"))
                if self.mode=="editor" and self.show_grid.get():
                    self.canvas.create_rectangle(ox+x*self.TILE_W,oy+y*self.TILE_H,ox+(x+1)*self.TILE_W,oy+(y+1)*self.TILE_H,outline="#475569",width=1)
        sx,sy=self.map_data.get("spawn",{}).get("x",1),self.map_data.get("spawn",{}).get("y",1)
        if self.mode=="editor":
            self.canvas.create_text(ox+sx*self.TILE_W,oy+sy*self.TILE_H,anchor="nw",text="S",fill="#ffffff",font=("Consolas",11,"bold"))
        for ent in self.map_data.get("entities",[]):
            if self.mode=="editor" and not self.layer_visible["Entities"].get(): continue
            if self.mode=="play" and self._hidden_underwater(self.map_data,ent): continue
            glyph=ent.get("glyph") or ("N" if ent.get("type")=="npc" else "!")
            color="#f472b6" if ent.get("type")=="npc" else "#facc15"
            self.canvas.create_text(ox+int(ent["x"])*self.TILE_W,oy+int(ent["y"])*self.TILE_H,anchor="nw",text=glyph,fill=color,font=("Consolas",11,"bold"))
        if self.mode=="play":
            self._apply_altitude_haze()
        if self._perf_enabled:
            self._update_performance_overlay()
        self.canvas.configure(scrollregion=(0,0,ox+self.map_data["width"]*self.TILE_W+20,oy+self.map_data["height"]*self.TILE_H+20))
        self._center_local_camera()
        if self.mode=="play":
            self._update_local_player_marker()
        legend="@ Player  S Spawn  N NPC  ! Object" if self.mode=="editor" else "@ Player  N NPC  ! Object"
        self._set_info(f"{self.map_data.get('name','Local Map')}\nPlanet: Earth\nSize: {self.map_data['width']} × {self.map_data['height']}\nMode: {'Map Maker' if self.mode=='editor' else 'Exploration'}\nElevation: {self.player_elevation}  |  Flight test: {'ON' if self.flight_test_enabled else 'OFF'}\nWeather: {self.map_data.get('weather',{}).get('type','clear')}\nSpawn: {sx}, {sy}\nEntities: {len(self.map_data.get('entities',[]))}\n\n{legend}")

    def _paint_line_cells(self, a, b):
        x0,y0=a; x1,y1=b; cells=[]
        dx=abs(x1-x0); sx=1 if x0<x1 else -1
        dy=-abs(y1-y0); sy=1 if y0<y1 else -1; err=dx+dy
        while True:
            cells.append((x0,y0))
            if x0==x1 and y0==y1: break
            e2=2*err
            if e2>=dy: err+=dy; x0+=sx
            if e2<=dx: err+=dx; y0+=sy
        return cells

    def _shape_cells(self, start, end, shape):
        x0,y0=start; x1,y1=end
        if shape=="Straight Line": return self._paint_line_cells(start,end)
        if shape in ("Square","Circle"):
            side=max(abs(x1-x0),abs(y1-y0)); x1=x0+(side if x1>=x0 else -side); y1=y0+(side if y1>=y0 else -side)
        left,right=sorted((x0,x1)); top,bottom=sorted((y0,y1))
        if shape in ("Square","Rectangle"):
            return [(x,y) for y in range(top,bottom+1) for x in range(left,right+1)]
        # Filled ellipse bounded by the drag rectangle; a 1-tile radius remains a dot.
        cx=(left+right)/2; cy=(top+bottom)/2
        rx=max(.5,(right-left+1)/2); ry=max(.5,(bottom-top+1)/2)
        if shape=="Circle": ry=rx
        cells=[]
        for y in range(top,bottom+1):
            for x in range(left,right+1):
                if ((x-cx)/rx)**2+((y-cy)/ry)**2<=1.0:
                    cells.append((x,y))
        return cells

    def _paint_cells(self, cells, record_undo=True):
        tile=self.selected_tool.get()
        size=max(1,int(self.brush_size.get())); radius=size//2
        if size>1:
            cells=[(cx+dx,cy+dy) for cx,cy in cells for dy in range(-radius,radius+1) for dx in range(-radius,radius+1)]
        layer=self.active_layer.get()
        if layer=="Entities":
            self.status.set("The Entities layer is for NPCs and interactive objects. Use Place / Configure Entity."); return
        if self.layer_locked[layer].get():
            self.status.set(f"{layer} is locked. Unlock it before painting."); return
        if record_undo: self._push_undo()
        # Maps are normalized when opened; do not re-normalize every layer on each mouse event.
        self.recent_tiles=[tile]+[t for t in self.recent_tiles if t!=tile]; self.recent_tiles=self.recent_tiles[:12]
        changed=[]
        for x,y in cells:
            if 0<=x<self.map_data["width"] and 0<=y<self.map_data["height"]:
                self.map_data["layers"][layer][y][x]=tile
                changed.append((x,y))
        self._compose_map_layer_cells(changed)
        self.status.set(f"Painting {tile} on {layer} layer ({len(changed)} tile(s)).")
        return changed

    def _preview_shape(self, cells):
        self.canvas.delete("paint_preview")
        ox,oy=12,34
        for x,y in cells:
            if 0<=x<self.map_data["width"] and 0<=y<self.map_data["height"]:
                self.canvas.create_rectangle(ox+x*self.TILE_W,oy+y*self.TILE_H,
                    ox+(x+1)*self.TILE_W,oy+(y+1)*self.TILE_H,
                    outline="#fbbf24",width=1,tags="paint_preview")

    def _left_click(self,event):
        if self.view=="planet":
            if self.mode=="editor":
                cell=self._world_cell_at(event)
                if cell:
                    self._world_paint(*cell); self.world_paint_anchor=cell
                    x,y=cell; self.player=[x,y]
                    biome=self._world_biome_at(x,y)
                    self._set_info("WORLD MAP EDITOR\n"+self._world_location_info())
                    self.coordinate_status.set(f"World Tile: {x}, {y}  |  Biome: {biome}")
                return "break"
            return self._select_world_from_event(event)
        cell=self._cell_at(event)
        if not cell or self.mode!="editor": return
        x,y=cell
        tool=self.editor_tool.get()
        tile=self.selected_tool.get()
        if tool=="Elevation":
            self._push_undo(); self._ensure_map_layers(self.map_data)
            self.map_data["elevation"][y][x]=int(getattr(self,"_elevation_paint_value",0))
            self.player_elevation=int(self.map_data["elevation"][y][x]); self._redraw()
            self.status.set(f"Elevation at ({x},{y}) set to {self._elevation_paint_value}."); return
        if tool=="Water Depth":
            if self.map_data["tiles"][y][x] not in ("water","deep_water","water_river","water_lake","water_pond","waterfall"):
                self.status.set("Water Depth Painter only applies to water tiles."); return
            self._push_undo(); self._ensure_map_layers(self.map_data)
            self.map_data["water_depth"][y][x]=int(getattr(self,"_water_depth_paint_value",3))
            self._redraw(); self.status.set(f"Underwater depth at ({x},{y}) set to {self._water_depth_paint_value}."); return
        if tool=="Water Floor":
            if self.map_data["tiles"][y][x] not in ("water","deep_water","water_river","water_lake","water_pond","waterfall"):
                self.status.set("Underwater Floor Painter only applies to water tiles."); return
            self._push_undo(); self._ensure_map_layers(self.map_data)
            self.map_data["water_floor"][y][x]=tile
            self._redraw(); self.status.set(f"Underwater floor at ({x},{y}) set to {tile}."); return
        if tool=="Bucket Fill": self._flood_fill(x,y); return
        if tool=="Eyedropper":
            self.selected_tool.set(self.map_data["tiles"][y][x]); self.recent_tiles=[self.selected_tool.get()]+[t for t in self.recent_tiles if t!=self.selected_tool.get()]; self.recent_tiles=self.recent_tiles[:12]; self.tile_search.set(""); self.status.set(f"Sampled {self.selected_tool.get()} from ({x},{y})."); return
        if tool=="Paste": self._paste_selection(x,y); return
        if tool=="Delete Entity":
            matches=[i for i,e in enumerate(self.map_data.get("entities",[])) if int(e.get("x",-1))==x and int(e.get("y",-1))==y]
            if matches: self._push_undo(); e=self.map_data["entities"].pop(matches[-1]); self.status.set(f"Deleted {e.get('name','entity')}.")
            else: self.status.set("No entity at that tile.")
            self._redraw(); return
        if tool=="Move Entity":
            if self._move_entity_index is None:
                matches=[i for i,e in enumerate(self.map_data.get("entities",[])) if int(e.get("x",-1))==x and int(e.get("y",-1))==y]
                if not matches: self.status.set("Select an entity tile first."); return
                self._move_entity_index=matches[-1]; self.status.set("Now click the destination tile for the selected entity."); return
            self._push_undo(); ent=self.map_data["entities"][self._move_entity_index]; ent["x"],ent["y"]=x,y; self._move_entity_index=None; self._redraw(); self.status.set(f"Moved entity to ({x},{y})."); return
        if tool in ("Duplicate Entity","Rotate Entity"):
            matches=[i for i,e in enumerate(self.map_data.get("entities",[])) if int(e.get("x",-1))==x and int(e.get("y",-1))==y]
            if not matches: self.status.set("No entity at that tile."); return
            ent=self.map_data["entities"][matches[-1]]; self._push_undo()
            if tool=="Rotate Entity":
                ent["rotation"]=(int(ent.get("rotation",0))+90)%360; self.status.set(f"Rotated {ent.get('name','entity')} to {ent['rotation']}°.")
            else:
                occupied={(int(e.get("x",-1)),int(e.get("y",-1))) for e in self.map_data.get("entities",[])}
                dest=next(((x+dx,y+dy) for dx,dy in ((1,0),(0,1),(-1,0),(0,-1)) if 0<=x+dx<self.map_data["width"] and 0<=y+dy<self.map_data["height"] and (x+dx,y+dy) not in occupied),None)
                if dest is None: self.status.set("No adjacent free tile available to duplicate this entity."); return
                clone=dict(ent); clone["x"],clone["y"]=dest; clone["name"]=str(ent.get("name","Entity"))+" Copy"; self.map_data["entities"].append(clone); self.status.set(f"Duplicated {ent.get('name','entity')} to {dest}.")
            self._redraw(); return
        if tool=="Select / Copy":
            self._selection_anchor=(x,y); self._selection=(x,y,x,y); self._redraw(); return
        if tool=="Set Spawn" or self._placement_mode=="spawn":
            self._push_undo()
            self.map_data["spawn"]={"x":x,"y":y}; self._placement_mode=None; self.status.set(f"Player spawn set to ({x}, {y})."); self._redraw()
        elif self._placement_mode=="delete_entity":
            entities=self.map_data.setdefault("entities",[])
            matches=[i for i,e in enumerate(entities) if int(e.get("x",-1))==x and int(e.get("y",-1))==y]
            if matches:
                self._push_undo()
                # Remove the topmost entity at this tile; repeated clicks remove stacked entities.
                removed=entities.pop(matches[-1])
                self.status.set(f"Deleted entity: {removed.get('name','Entity')} at ({x}, {y}).")
            else:
                self.status.set(f"No entity at ({x}, {y}).")
            self._placement_mode=None
            self._redraw()
        elif self._placement_mode=="entity" or tool=="Place NPC":
            if self.layer_locked["Entities"].get():
                self.status.set("Entities layer is locked. Unlock it before placing entities."); return
            kind="npc" if tool=="Place NPC" else (self.entity_type.get().strip() or "npc")
            default=self.selected_npc.get().strip() if kind=="npc" else self.object_name.get().strip()
            if kind == "npc" and default == "New NPC": default = "Unnamed NPC"
            name=simpledialog.askstring("Entity Name", "Name this NPC / object / interaction:",initialvalue=default or "New Entity",parent=self.win)
            if not name: return
            default_interaction = "door" if self.map_data["tiles"][y][x] == "door" else ("talk" if kind=="npc" else "inspect")
            interaction=simpledialog.askstring("Interaction Type","Interaction key (talk, vendor, quest, inspect, training, door, heal, custom):",initialvalue=default_interaction,parent=self.win)
            if interaction is None: return
            glyph=simpledialog.askstring("Map Glyph","Single character to display on the map:",initialvalue=("N" if kind=="npc" else "!"),parent=self.win) or ("N" if kind=="npc" else "!")
            interaction_key=interaction.strip() or "inspect"
            self._push_undo()
            ent={"type":"door" if interaction_key=="door" else kind,"name":name.strip(),"x":x,"y":y,"interaction":interaction_key,"glyph":glyph[0]}
            self.map_data.setdefault("entities",[]).append(ent); self._placement_mode=None; self.status.set(f"Placed {kind}: {name} at ({x}, {y})."); self._redraw()
        else:
            self._paint_anchor=cell; self._paint_last=cell
            self.canvas.delete("paint_preview")
            shape=self.paint_shape.get()
            if shape=="Brush":
                changed=self._paint_cells([cell]); self._redraw_local_cells(changed)
            else:
                self._preview_shape([cell])

    def _paint_drag_motion(self,event):
        if self.view=="planet" and self.mode=="editor":
            cell=self._world_cell_at(event)
            if cell and cell!=self.world_paint_anchor:
                self._world_paint(*cell); self.world_paint_anchor=cell
            return
        if self.view!="local" or self.mode!="editor": return
        if self.editor_tool.get()=="Select / Copy" and self._selection_anchor:
            cell=self._cell_at(event)
            if cell:
                ax,ay=self._selection_anchor; self._selection=(ax,ay,cell[0],cell[1]); self.canvas.delete("selection_preview")
                x0,y0,x1,y1=self._selection; l,r=sorted((x0,x1)); t,b=sorted((y0,y1)); ox,oy=12,34
                self.canvas.create_rectangle(ox+l*self.TILE_W,oy+t*self.TILE_H,ox+(r+1)*self.TILE_W,oy+(b+1)*self.TILE_H,outline="#fbbf24",width=2,tags="selection_preview")
            return
        if self._paint_anchor is None or self._placement_mode is not None: return
        cell=self._cell_at(event)
        if not cell: return
        shape=self.paint_shape.get()
        if shape=="Brush":
            if cell!=self._paint_last:
                changed=self._paint_cells(self._paint_line_cells(self._paint_last,cell), record_undo=False); self._paint_last=cell; self._redraw_local_cells(changed)
        else:
            self._preview_shape(self._shape_cells(self._paint_anchor,cell,shape))

    def _paint_drag_release(self,event):
        if self.view=="planet" and self.mode=="editor":
            self.world_paint_anchor=None
            return
        if self.editor_tool.get()=="Select / Copy" and self._selection_anchor:
            cell=self._cell_at(event) or self._selection_anchor; ax,ay=self._selection_anchor
            self._selection_anchor=None; self._copy_selection((ax,ay,cell[0],cell[1])); return
        anchor = self._paint_anchor
        try:
            if anchor is None:
                return
            cell = self._cell_at(event) or self._paint_last or anchor
            if cell and self.view == "local" and self.mode == "editor" and self._placement_mode is None:
                shape = self.paint_shape.get()
                if shape != "Brush":
                    self._paint_cells(self._shape_cells(anchor, cell, shape))
                self._redraw()
        finally:
            self._paint_anchor = None
            self._paint_last = None
            if hasattr(self, "canvas"):
                self.canvas.delete("paint_preview")

    def _right_click(self,event):
        if self.view=="planet":
            self.enter_local(); return
        cell=self._cell_at(event)
        if not cell: return
        x,y=cell
        if self.mode=="editor":
            before=len(self.map_data.get("entities",[]));
            if any(int(e.get("x",-1))==x and int(e.get("y",-1))==y for e in self.map_data.get("entities",[])): self._push_undo()
            self.map_data["entities"]=[e for e in self.map_data.get("entities",[]) if not (int(e.get("x",-1))==x and int(e.get("y",-1))==y)]
            self.status.set("Removed entity at tile." if len(self.map_data["entities"])<before else "No entity at tile."); self._redraw(); return
        ent=next((e for e in self.map_data.get("entities",[]) if int(e.get("x",-1))==x and int(e.get("y",-1))==y),None)
        if ent:
            details=f"{ent.get('name','Unknown')}\nType: {ent.get('type')}\nInteraction: {ent.get('interaction','inspect')}\nCoordinates: {x}, {y}\n\nGame dialogue/vendor integration is a later milestone."
        else:
            tile=self.map_data["tiles"][y][x]; details=f"{self.TILE_INFO.get(tile,self.TILE_INFO['grass'])[2]}\nCoordinates: {x}, {y}\n\nRight-click interaction target."
        self._set_info(details); self.status.set(f"Selected tile ({x}, {y}).")
        menu=tk.Menu(self.win,tearoff=0); menu.add_command(label="Inspect",command=lambda:self._set_info(details))
        if ent: menu.add_command(label="Edit entity properties",command=lambda:self._edit_entity(ent))
        menu.tk_popup(event.x_root,event.y_root)

    def arm_placement(self,mode):
        self.mode="editor"; self.view="local"; self._placement_mode=mode
        if mode=="delete_entity": self.editor_tool.set("Delete Entity")
        elif mode=="spawn": self.editor_tool.set("Set Spawn")
        elif mode=="entity": self.editor_tool.set("Place NPC" if self.entity_type.get()=="npc" else "Paint")
        self._redraw()
        prompts={"spawn":"Click a tile to set the player spawn.","entity":"Click a tile to place an entity.","delete_entity":"Click an entity on the map to delete it."}
        self.status.set(prompts.get(mode,"Click a tile."))

    def arm_entity_placement(self): self.arm_placement("entity")

    def _edit_entity(self,ent):
        self._push_undo()
        name=simpledialog.askstring("Edit Entity","Name:",initialvalue=ent.get("name","Entity"),parent=self.win)
        if name is not None: ent["name"]=name.strip() or ent.get("name","Entity")
        interaction=simpledialog.askstring("Edit Entity","Interaction type:",initialvalue=ent.get("interaction","inspect"),parent=self.win)
        if interaction is not None: ent["interaction"]=interaction.strip() or "inspect"
        glyph=simpledialog.askstring("Edit Entity","Map glyph (one character):",initialvalue=ent.get("glyph","N"),parent=self.win)
        if glyph: ent["glyph"]=glyph[0]
        for key,label in (("dialogue","Dialogue"),("shop_id","Shop / inventory ID"),("quest_id","Quest ID"),("movement","Movement behavior")):
            value=simpledialog.askstring("Entity Properties",f"{label} (leave blank to keep current):",initialvalue=ent.get(key,""),parent=self.win)
            if value is not None and value.strip(): ent[key]=value.strip()
        blocks=messagebox.askyesno("Entity Collision","Should this entity block player movement?",parent=self.win)
        ent["blocks_movement"]=bool(blocks)
        self._redraw()

    def edit_selected_entity(self):
        if not self.map_data.get("entities"):
            messagebox.showinfo("Edit Entity","There are no entities on this map.",parent=self.win); return
        choices=[f"{i}: {e.get('name','Entity')} ({e.get('x')},{e.get('y')})" for i,e in enumerate(self.map_data["entities"])]
        chosen=simpledialog.askstring("Select Entity","Enter entity number:\n"+"\n".join(choices),parent=self.win)
        if chosen is None: return
        try: ent=self.map_data["entities"][int(chosen)]
        except Exception:
            messagebox.showerror("Edit Entity","Invalid entity number.",parent=self.win); return
        self._edit_entity(ent)

    def rename_map(self):
        name=simpledialog.askstring("Rename Map","New map name:",initialvalue=self.map_data.get("name","Local Map"),parent=self.win)
        if name and name.strip():
            self._push_undo(); self.map_data["name"]=name.strip(); self.status.set(f"Map renamed to {name.strip()}. Save the template to keep this name."); self._redraw()

    def duplicate_map(self):
        self._push_undo(); clone=json.loads(json.dumps(self.map_data)); clone["name"]=str(clone.get("name","Map"))+" Copy"; clone["map_id"]=self._slug(clone["name"])
        self.map_data=clone; self.status.set(f"Created editable copy: {clone['name']}. Save it as a separate template."); self._redraw()

    def resize_map(self):
        w=simpledialog.askinteger("Resize Map","New map width (1–200):",initialvalue=self.map_data["width"],minvalue=1,maxvalue=200,parent=self.win)
        if w is None: return
        h=simpledialog.askinteger("Resize Map","New map height (1–200):",initialvalue=self.map_data["height"],minvalue=1,maxvalue=200,parent=self.win)
        if h is None: return
        self._push_undo()
        old=self.map_data["tiles"]; old_h=len(old); old_w=len(old[0]) if old else 0
        tiles=[["grass" for _ in range(w)] for _ in range(h)]
        for y in range(min(h,old_h)):
            for x in range(min(w,old_w)): tiles[y][x]=old[y][x]
        self._ensure_map_layers(self.map_data)
        resized_layers={}
        for lname,old_layer in self.map_data["layers"].items():
            grid=[[None for _ in range(w)] for _ in range(h)]
            for yy in range(min(h,len(old_layer))):
                for xx in range(min(w,len(old_layer[yy]))): grid[yy][xx]=old_layer[yy][xx]
            resized_layers[lname]=grid
        self.map_data["layers"]=resized_layers
        self.map_data["tiles"]=tiles; self.map_data["width"]=w; self.map_data["height"]=h
        self._compose_map_layers()
        self.map_data["entities"]=[e for e in self.map_data.get("entities",[]) if 0<=int(e.get("x",-1))<w and 0<=int(e.get("y",-1))<h]
        sp=self.map_data.setdefault("spawn",{"x":0,"y":0}); sp["x"]=min(w-1,max(0,int(sp.get("x",0)))); sp["y"]=min(h-1,max(0,int(sp.get("y",0))))
        self.status.set(f"Resized map to {w} × {h}; preserved overlapping tiles and valid entities."); self._redraw()

    def save_map(self):
        name=simpledialog.askstring("Save Map Template","Template name:",initialvalue=self.map_data.get("name","Untitled Map"),parent=self.win)
        if not name: return
        self.map_data["name"]=name.strip()
        if self.map_data.get("map_type")=="interior" or self.map_data.get("is_interior"):
            self.map_data["map_type"]="interior"; self.map_data["is_interior"]=True
        safe=re.sub(r"[^A-Za-z0-9_-]+","_",self.map_data["name"]).strip("_") or "map"
        path=self.map_path/(safe.lower()+".json")
        self.map_data["map_id"]=path.stem
        self._ensure_map_layers(self.map_data); self._compose_map_layers()
        self.map_data.setdefault("spawn_points",{})["default"]={"x":int(self.map_data.get("spawn",{}).get("x",1)),"y":int(self.map_data.get("spawn",{}).get("y",1))}
        try:
            path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(self.map_data,indent=2),encoding="utf-8")
            self.status.set(f"Saved reusable map template: {path.name}. Fixed areas load it automatically when its name matches the area.")
        except Exception as exc: messagebox.showerror("Map Save Failed",str(exc),parent=self.win)

    def load_map(self):
        path=filedialog.askopenfilename(parent=self.win,initialdir=str(self.map_path),filetypes=[("Map JSON","*.json"),("All files","*.*")])
        if not path: return
        try:
            data=self._read_map_template(Path(path)); w,h=int(data["width"]),int(data["height"])
            data.setdefault("spawn_points",{})["default"]={"x":int(data["spawn"].get("x",1)),"y":int(data["spawn"].get("y",1))}
            self._push_undo(); self.map_data=data; self.player=[min(w-1,max(0,int(data["spawn"].get("x",1)))),min(h-1,max(0,int(data["spawn"].get("y",1))))]
            self.view="local"; self.mode="editor"; self._redraw(); self.status.set(f"Loaded map template: {Path(path).name}")
        except Exception as exc: messagebox.showerror("Map Load Failed",str(exc),parent=self.win)

    def clear_local_map(self):
        """Clear the currently edited local map to a blank, all-grass canvas."""
        if self.view != "local":
            messagebox.showinfo("Clear Map", "Open a local map in the Map Maker before clearing it.", parent=self.win)
            return
        if self.mode != "editor":
            messagebox.showinfo("Clear Map", "Enter the Map Maker before clearing this map.", parent=self.win)
            return
        confirmed = messagebox.askyesno(
            "Clear Local Map",
            "Replace every tile with grass and remove all placed entities?\n\n"
            "The map name, dimensions, and map ID will be kept. The player spawn "
            "will be moved to the center. This cannot be undone unless you saved a template first.",
            parent=self.win,
        )
        if not confirmed:
            return
        width = int(self.map_data.get("width", self.MAP_W))
        height = int(self.map_data.get("height", self.MAP_H))
        self._push_undo()
        self.map_data["tiles"] = [["grass" for _ in range(width)] for _ in range(height)]
        self.map_data["layers"] = {name:[[None for _ in range(width)] for _ in range(height)] for name in self.LAYER_NAMES}
        self.map_data["layers"]["Ground"] = [["grass" for _ in range(width)] for _ in range(height)]
        self.map_data["entities"] = []
        spawn = {"x": width // 2, "y": height // 2}
        self.map_data["spawn"] = dict(spawn)
        self.map_data["spawn_points"] = {"default": dict(spawn)}
        self.map_data["generated"] = False
        self.player = [spawn["x"], spawn["y"]]
        self._placement_mode = None
        self.view = "local"
        self.mode = "editor"
        self._redraw()
        self.status.set(f"Cleared {self.map_data.get('name', 'local map')}: {width} × {height} grass tiles; entities removed.")


if __name__ == "__main__":
    root = tk.Tk()
    app = DBUJ3App(root)
    root.mainloop()
