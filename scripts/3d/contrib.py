"""Public GitHub numbers for the contribution picture: python contrib.py -> contrib.json. Uses GITHUB_TOKEN, or the gh sign-in."""
import json, os, subprocess, urllib.request
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__)); USER = 'chandan-kumar-git'
SHOWN = ['tunnelscope', 'aura-cv', 'cve-explainer', 'raksha-netra', 'url-shield-api', 'forex-arbitrage-detector', 'creditclarity', 'virasat-shield', 'gridmatrix-energy-trading']   # the public repos on the page
CODE = ['TypeScript', 'Python', 'JavaScript', 'Java', 'Solidity', 'Kotlin', 'Jupyter Notebook', 'YARA', 'PLpgSQL']   # styling and markup are left out
Q = '{user(login:"%s"){repositories(privacy:PUBLIC,ownerAffiliations:OWNER,first:100){totalCount nodes{name languages(first:20){edges{size node{name}}}}} contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date weekday contributionCount}}}}}}' % USER
tok = os.environ.get('GITHUB_TOKEN') or subprocess.run(['gh', 'auth', 'token'], capture_output=True, text=True).stdout.strip()
r = urllib.request.Request('https://api.github.com/graphql', json.dumps({'query': Q}).encode(), {'Authorization': 'bearer ' + tok, 'User-Agent': 'profile-readme'})
u = json.load(urllib.request.urlopen(r, timeout=30))['data']['user']; cal = u['contributionsCollection']['contributionCalendar']; c = Counter()
for n in u['repositories']['nodes']:
    if n['name'] in SHOWN:
        for e in n['languages']['edges']:
            if e['node']['name'] in CODE: c[e['node']['name']] += e['size']
t = sum(c.values()); o = {'total': cal['totalContributions'], 'repos': u['repositories']['totalCount'], 'weeks': [[[d['weekday'], d['contributionCount']] for d in w['contributionDays']] for w in cal['weeks']],
     'from': cal['weeks'][0]['contributionDays'][0]['date'], 'to': cal['weeks'][-1]['contributionDays'][-1]['date'], 'langs': [[k, round(v / t * 100, 1)] for k, v in c.most_common(5)]}
json.dump(o, open(HERE + '/contrib.json', 'w'), separators=(',', ':')); print(o['total'], o['repos'], o['from'], o['to'], o['langs'], len(o['weeks']))
