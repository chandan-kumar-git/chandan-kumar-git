<p><a href="https://github.com/chandan-kumar-git?tab=repositories"><img align="top" width="100%" src="assets/machine/00-name.svg" alt="Chandan Kumar, security and AI engineer. I build systems that check whether an input can be trusted, and show why. Marbles roll down the letters of the name and into a machine."></a><a href="https://tunnlescope.vercel.app"><img align="top" width="100%" src="assets/machine/01-tunnelscope.svg" alt="TunnelScope grades VPN tunnels from A to F without decrypting a packet. Eleven sealed marbles sort themselves into grade bins."></a><a href="https://aura-cv-phi.vercel.app"><img align="top" width="100%" src="assets/machine/02-aura-cv.svg" alt="AURA-CV logs every AI model check in a hash chain, so one edited record breaks all that follow, like dominoes."></a><a href="https://model-analysis-for-the-arbitage-sys.vercel.app"><img align="top" width="100%" src="assets/machine/03-arbitrage.svg" alt="Arbitrage Detector: Bellman-Ford finds the loop of currencies that pays you back extra."></a><a href="https://nutrisense-ai-p020.vercel.app"><img align="top" width="100%" src="assets/machine/04-nutrisense.svg" alt="NutriSense AI spots nutrient gaps in your meals and picks Indian food to help close them."></a><a href="https://creditclarity-ai.vercel.app"><img align="top" width="100%" src="assets/machine/05-creditclarity.svg" alt="CreditClarity: credit scores that show every reason they went up or down, on a balance scale."></a><a href="https://elysian-charity.vercel.app"><img align="top" width="100%" src="assets/machine/06-elysian.svg" alt="Elysian: donations wait in a smart contract until the NGO is verified."></a><a href="https://github.com/chandan-kumar-git?tab=repositories"><img align="top" width="100%" src="assets/machine/07-toolbox.svg" alt="Built with TypeScript, Python, React, Next.js, Java, FastAPI, Solidity, Flutter, Three.js and Docker."></a></p>

### Open a project

Every floor of the machine is clickable. Here is what is behind each one. Prefer no motion? See the [still version](STILL.md).

**TunnelScope** ([live](https://tunnlescope.vercel.app), [code](https://github.com/chandan-kumar-git/tunnelscope))<br>
Reads IPsec traffic without the keys: IKE version, cipher suite, forward secrecy, packet sizes and timing. It grades the tunnel, then shows the strongSwan config change that fixes each problem. TypeScript and React, all in the browser.

**AURA-CV** ([live](https://aura-cv-phi.vercel.app), [code](https://github.com/chandan-kumar-git/aura-cv))<br>
Integrity checks for computer-vision data, models and inference records, built to run air-gapped. The signed audit log, policy engine and console are built. The detectors themselves are still in progress, and the demo says so. Python, FastAPI and React.

**Arbitrage Detector** ([3D walkthrough](https://model-analysis-for-the-arbitage-sys.vercel.app), [code](https://github.com/chandan-kumar-git/forex-arbitrage-detector))<br>
A Java Swing desktop app fed by a socket server. It turns exchange rates into a graph and hunts for negative cycles. Spring Boot, JDBC and MySQL, with a web version.

**NutriSense AI** ([live](https://nutrisense-ai-p020.vercel.app), [code](https://github.com/chandan-kumar-git/nutrisense-ai), [Android app](https://github.com/chandan-kumar-git/nutrisense-ai/releases/latest))<br>
Scan or log a meal, see which nutrients you are short on, and get specific Indian foods with the reason shown. React and Capacitor.

**CreditClarity** ([live](https://creditclarity-ai.vercel.app), [code](https://github.com/chandan-kumar-git/creditclarity))<br>
Issuer credit scores with the features and news events that moved them, explained in plain language by Gemini. Runs on demo data. Next.js and Genkit.

**Elysian Charity** ([live](https://elysian-charity.vercel.app), [code](https://github.com/chandan-kumar-git/elysian-charity))<br>
Donations go into a Solidity contract, only verified NGOs can receive funds, and every movement is public. Next.js and Flutter clients.

**More:** [CVE Explainer](https://github.com/chandan-kumar-git/cve-explainer) predicts severity and explains it in plain English. [Virasat Shield](https://github.com/chandan-kumar-git/virasat-shield) protects community archives. [Raksha Netra](https://github.com/chandan-kumar-git/raksha-netra) handles defence cyber incidents. [Nagrik Setu](https://github.com/chandan-kumar-git/nagrik-setu) tracks civic issues.

<details>
<summary><b>How the machine works</b></summary>
<br>

GitHub does not run JavaScript in a README, so every motion is simulated first in Python and then baked into CSS keyframes inside plain SVG files.

- **Marbles:** a small physics engine with gravity, spin, friction and collisions, running at 480 steps per second. The marbles sitting in the gaps of my name settled there on their own.
- **TunnelScope:** 11 marbles for the app's 11 demo tunnels, sorted into the grades those tunnels are expected to get.
- **AURA-CV:** the hashes on the dominoes are real SHA-256 prefixes. One record is edited and the rest are recomputed.
- **Arbitrage Detector:** a real Bellman-Ford run on the project's base prices with one stale quote added.
- **NutriSense AI:** a greedy search over the app's own food table picks the four dishes.
- **CreditClarity:** the feature weights of one demo issuer, on a damped balance.

The source is in [`scripts/`](scripts).

</details>
