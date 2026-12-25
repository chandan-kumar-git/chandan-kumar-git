"""Colours of the set. Flat studio backdrops in the spirit of 1970s Olivetti and Braun product posters: one colour per picture, no gradients."""
TOMATO, PETROL, MUSTARD, BOTTLE, BONE, INKY = '#B5371D', '#23566B', '#DFA32C', '#26503F', '#D3CDC0', '#1C1E21'
BG = dict(nf=TOMATO, ts=PETROL, au=BOTTLE, rn=MUSTARD, cv=PETROL, ur=TOMATO, vi=MUSTARD, ar=BOTTLE, cr=TOMATO, gr=PETROL, kb=BONE, kp=BONE, gh=PETROL, ab=MUSTARD, ap=MUSTARD, he=BOTTLE, gl=INKY)
LIGHT = {MUSTARD, BONE}   # backdrops that take dark text
# older purple tints, replaced by neutral ones wherever they appear
REMAP = {'#0B0A12': '#0C0D0E', '#1C1826': '#1A1B1D', '#22202A': '#222325', '#2B2635': '#28292C', '#4A4458': '#4C4F52', '#B9B6C2': '#BABBBC', '#C3BCD0': '#C9CBCC', '#D3CCF5': '#E4E8EA', '#15131C': '#151617', '#3B3046': '#333538',
         '#332C42': '#2C2E31', '#3A3347': '#333538', '#6B5F7E': '#5E6266', '#8F8A9C': '#8E9194', '#17131F': '#151617', '#17141C': '#161718', '#1B1424': '#1A1613', '#40364F': '#33352F', '#5A4672': '#2F604C', '#5B57A0': '#56707A', '#7E88E8': '#8FB0BE',
         '#8A8CF0': '#9CBCCB', '#8E84B4': '#A9AEA8', '#CFC6F2': '#DCE4E6', '#3B3349': '#2B2D30', '#E4DAF7': '#E6EAEA', '#1D1A24': '#1A1B1D', '#B9B6C8': '#8E9194', '#E8EEFF': '#EEF1F2', '#F2F4FF': '#F3F4F3'}
