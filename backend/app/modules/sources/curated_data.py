"""Pre-seeded curated articles across the 5 core intellectual domains with hidden rubrics."""

from typing import Any

CURATED_ARTICLES: list[dict[str, Any]] = [
    {
        "id": "11111111-1111-1111-1111-111111111111",
        "title": "How Distributed Consensus Works: The Core of Raft",
        "domain": "tech",
        "url": "https://raft.github.io/raft.pdf",
        "content_markdown": """# How Distributed Consensus Works: The Core of Raft

Distributed systems must maintain consistent state across multiple machines even in the face of network partitions, latency spikes, and server crashes. This challenge is solved through consensus algorithms. While Paxos was historically the gold standard, its complexity made implementation notoriously error-prone. The Raft consensus algorithm was designed specifically around understandability and formal decomposition into independent subproblems.

## The Consensus Problem and State Machine Replication

In a distributed cluster, consensus means multiple nodes agree on values or sequences of actions. Raft implements consensus via **State Machine Replication**. Each server maintains a state machine and a log. The state machine is the component that executes business logic (for example, a key-value store). If all servers execute the exact same sequence of log commands in the same order, their state machines will deterministically arrive at the exact same state.

## Decomposition into Three Core Subproblems

Raft decomposes the consensus challenge into three distinct subproblems:
1. **Leader Election:** A single leader is chosen to manage the replicated log. If the leader fails, a new leader is elected.
2. **Log Replication:** The leader accepts log entries from clients, replicates them across followers, and tells followers when it is safe to apply them to their state machines.
3. **Safety Invariants:** If any server has applied a particular log entry to its state machine, no other server will ever apply a different command for the same log index.

## Leader Election and Randomized Heartbeat Timers

At any given time, a Raft node is in one of three states: **Leader**, **Follower**, or **Candidate**.
- Normal operation begins with all nodes as followers. Followers remain passive as long as they receive periodic heartbeats (`AppendEntries` RPCs with no log data) from a valid leader.
- If a follower's election timer expires without receiving a heartbeat, it assumes the leader has crashed. The follower transitions to candidate state, increments its current term, votes for itself, and broadcasts `RequestVote` RPCs to all peers.
- If a candidate receives affirmative votes from a majority of nodes in the cluster (a quorum, e.g., 3 out of 5 nodes), it becomes the new leader and immediately broadcasts heartbeats to assert authority.
- **Randomized election timeouts** (e.g., between 150ms and 300ms) prevent split votes, where multiple candidates simultaneously claim votes and prevent anyone from reaching a majority.

## Log Replication and the Commit Rule

Once elected, the leader acts as the sole entry point for client requests:
1. When a client sends a command, the leader appends it to its own local log as an uncommitted entry with the current term.
2. The leader sends `AppendEntries` RPCs containing the new entry to all follower nodes.
3. Once the entry has been replicated onto a majority of nodes, the leader marks the entry as **committed**.
4. The leader applies the committed entry to its state machine and returns the result to the client.
5. In subsequent heartbeats, the leader informs followers of the highest committed index, and followers apply the entry to their local state machines.

## Safety and the Election Restriction

To guarantee consistency, Raft enforces a crucial safety invariant: a candidate can only be elected if its log is at least as up-to-date as any other candidate's log. When voting, a node rejects any candidate whose log is older or shorter than its own. Because committed entries are stored on a majority of servers, and any winning candidate must receive votes from a majority, at least one node in that voting quorum contains all committed entries. Consequently, a newly elected leader is guaranteed to already hold every committed entry from all previous terms.""",
        "rubric": {
            "core_concepts": [
                "State Machine Replication",
                "Leader Election and Terms",
                "Log Replication and Quorums",
                "Safety Invariants and Commit Rule",
            ],
            "causal_claims": [
                "Periodic leader heartbeats reset follower election timers, preventing unnecessary and disruptive election cycles.",
                "Randomized election timeouts stagger candidate declarations, breaking symmetric split votes and ensuring a clear majority emerges quickly.",
                "Requiring majority quorum acknowledgment before committing guarantees that any future leader will overlap with at least one node holding the committed entry.",
                "Followers reject vote requests from candidates with less up-to-date logs, ensuring uncommitted or outdated nodes cannot overwrite historical state.",
            ],
            "target_jargon": [
                "state machine replication",
                "quorum",
                "heartbeat",
                "uncommitted entry",
                "candidate",
                "term",
                "appendentries",
            ],
            "common_misconceptions": [
                "Assuming a leader can arbitrarily overwrite or delete committed entries in follower logs.",
                "Believing that distributed consensus requires 100% of cluster nodes to remain online simultaneously.",
                "Thinking that followers directly communicate consensus with clients rather than routing exclusively through the leader.",
            ],
        },
    },
    {
        "id": "22222222-2222-2222-2222-222222222222",
        "title": "CRISPR-Cas9: Molecular Scissors of Targeted Gene Editing",
        "domain": "science",
        "url": "https://www.nature.com/articles/nature12586",
        "content_markdown": """# CRISPR-Cas9: Molecular Scissors of Targeted Gene Editing

The ability to make precise modifications to the DNA of living organisms has revolutionized medicine, biotechnology, and agricultural genetics. At the center of this revolution is CRISPR-Cas9, an adaptive immune mechanism naturally discovered in bacteria that researchers repurposed into a universal, programmable tool for targeted genome editing.

## Natural Origins in Bacterial Immunity

In nature, bacteria face constant viral predation by bacteriophages. To defend against viral infection, bacteria capture small fragments of invading viral DNA and store them inside genomic repeat arrays known as CRISPR (Clustered Regularly Interspaced Short Palindromic Repeats). When the bacterium or its descendants encounter the same virus again, they transcribe these stored sequences into small guide RNAs. These RNAs associate with Cas (CRISPR-associated) endonucleases to recognize and cut the matching viral DNA, rendering the virus harmless.

## The Core Machinery: Cas9 and Guide RNA

In biotechnology, the system was simplified into a two-component molecular machine:
1. **Cas9 Endonuclease:** An enzyme that functions as molecular scissors capable of cleaving both strands of a double-stranded DNA helix.
2. **Single Guide RNA (sgRNA):** An engineered synthetic RNA molecule combining the targeting spacer sequence (20 nucleotides) with the scaffold structure required for Cas9 binding.

The researcher simply customizes the 20-nucleotide sequence of the guide RNA to match any unique target location in the host organism's genome. Cas9 uses this RNA sequence as an exact template, scanning the genome until it finds a complementary match.

## The Crucial Role of the PAM Sequence

Before Cas9 can unwind and inspect a DNA sequence for a match with its guide RNA, it must find a specific short motif called the **PAM (Protospacer Adjacent Motif)**. For standard *Streptococcus pyogenes* Cas9, the PAM sequence is `NGG` (any nucleotide followed by two guanines).
- If Cas9 encounters a complementary 20-nucleotide sequence that lacks an adjacent PAM, it will not bind or cleave the DNA.
- This mechanism protects the bacterium from destroying its own CRISPR storage array (which lacks PAM sequences) and provides a fast physical trigger for Cas9 unwinding in foreign targets.

## DNA Cleavage and Cellular Repair Pathways

Once Cas9 binds to the PAM sequence and confirms a complementary match with its guide RNA, its two catalytic domains (HNH and RuvC) each sever one strand of the DNA backbone. This produces a targeted **Double-Strand Break (DSB)** three nucleotides upstream of the PAM.

Crucially, Cas9 does not edit the gene directly; it only introduces the cut. The actual genetic alteration is performed by the host cell's endogenous DNA repair machinery through one of two pathways:
1. **Non-Homologous End Joining (NHEJ):** The cell's rapid default repair mechanism that simply stitches the two broken ends back together. This process is error-prone and frequently introduces random insertions or deletions (indels). When an indel occurs in a protein-coding sequence, it causes a frameshift mutation that inactivates or "knocks out" the targeted gene.
2. **Homology-Directed Repair (HDR):** A high-fidelity repair pathway active during cell division. If researchers supply a synthetic donor DNA template alongside CRISPR-Cas9, the cell copies the donor sequence into the break site via homologous recombination, enabling precise gene insertion or correction.""",
        "rubric": {
            "core_concepts": [
                "Bacterial Adaptive Immunity",
                "Cas9 Endonuclease and Guide RNA",
                "Protospacer Adjacent Motif (PAM)",
                "Double-Strand Breaks and Cellular Repair (NHEJ vs HDR)",
            ],
            "causal_claims": [
                "Base pairing between the 20-nucleotide guide RNA and genomic DNA directs Cas9 cleavage specifically to the target locus.",
                "Recognition of the adjacent PAM sequence acts as a mandatory physical key that triggers Cas9 DNA unwinding and catalytic activation.",
                "Error-prone Non-Homologous End Joining (NHEJ) repair generates insertion/deletion frameshifts that disable the targeted gene.",
                "Supplying an exogenous donor DNA template during Homology-Directed Repair (HDR) allows precise gene insertion rather than random disruption.",
            ],
            "target_jargon": [
                "endonuclease",
                "protospacer adjacent motif",
                "guide rna",
                "double-strand break",
                "non-homologous end joining",
                "homology-directed repair",
                "frameshift mutation",
            ],
            "common_misconceptions": [
                "Believing Cas9 itself inserts new genetic code or rewrites sequences without cellular repair mechanisms.",
                "Assuming Cas9 will bind and cleave any matching sequence even if the PAM motif is absent.",
                "Thinking that CRISPR-Cas9 was invented from scratch by human chemists rather than discovered as a natural bacterial immune system.",
            ],
        },
    },
    {
        "id": "33333333-3333-3333-3333-333333333333",
        "title": "The Illusion of Competence and the Testing Effect",
        "domain": "psychology",
        "url": "https://www.psychologicalscience.org/journals/cd/11_6/roediger.cfm",
        "content_markdown": """# The Illusion of Competence and the Testing Effect

When students, researchers, and professionals study complex topics, they routinely choose study methods that feel productive but produce poor long-term retention. Cognitive psychology explains this widespread disconnect through two well-documented phenomena: the **Illusion of Competence** and the **Testing Effect** (retrieval practice).

## The Fluency Heuristic and Illusions of Mastery

Why do learners gravitate toward passive re-reading, highlighting, and watching lecture recaps? The answer lies in **cognitive fluency**. When a person reads a well-written passage repeatedly, their brain processes the words with increasing speed and ease. The brain misinterprets this ease of perception as evidence of conceptual mastery.

This is the **Illusion of Competence**: recognizing a concept while looking at it creates the false conviction that you will be able to retrieve and apply that concept when the book is closed. In reality, passive familiarity relies on external perceptual cues that vanish during an exam, interview, or real-world problem.

## The Testing Effect (Retrieval Practice)

In contrast to passive review, cognitive science has repeatedly demonstrated the power of the **Testing Effect**. In seminal studies by Roediger and Karpicke, students who spent time testing themselves on material remembered significantly more after one week than students who spent equivalent time repeatedly studying the text, even though the re-reading group reported feeling much more confident.

Active retrieval alters the memory trace itself. When the brain is forced to reach into memory, assemble disparate neural connections, and articulate an answer without cues:
1. It strengthens the memory's retrieval route, making future access faster and more reliable.
2. It reorganizes mental models, establishing causal associations between related concepts.
3. It exposes subtle comprehension gaps that passive review glides over.

## The Principle of Desirable Difficulties

Psychologist Robert Bjork introduced the concept of **Desirable Difficulties**: learning conditions that create challenge, effort, and temporary slowing during acquisition lead to substantially higher long-term retention and flexible transfer.
- Effortless study feels satisfying because performance during the study session is high, but forgetting is rapid.
- Effortful study (such as explaining a concept to a novice, generating answers before seeing solutions, or spaced self-testing) feels frustrating, but triggers deep cognitive encoding.

## Metacognitive Calibration Through Teaching

Teaching another person—the cornerstone of the Feynman Technique—serves as the ultimate retrieval exercise. When an expert explains an idea to a beginner, they are stripped of technical jargon and forced to translate abstract schemas into plain causal explanations. This process acts as an immediate diagnostic mirror: any step the teacher cannot articulate simply is exposed as an unmastered assumption, restoring accurate **metacognitive calibration**.""",
        "rubric": {
            "core_concepts": [
                "Cognitive Fluency and Illusions of Competence",
                "The Testing Effect (Active Retrieval Practice)",
                "Desirable Difficulties Framework",
                "Metacognitive Calibration via Explanation",
            ],
            "causal_claims": [
                "Perceptual fluency from repeated reading causes an overestimation of conceptual mastery because recognition is mistaken for retrieval capacity.",
                "Active retrieval alters and strengthens neural pathways, ensuring long-term memory durability compared to passive review.",
                "Introducing desirable difficulties during study triggers deeper cognitive processing despite feeling subjectively more difficult.",
                "Explaining ideas in plain, non-jargon language exposes hidden causal gaps, aligning perceived competence with actual understanding.",
            ],
            "target_jargon": [
                "cognitive fluency",
                "retrieval practice",
                "testing effect",
                "desirable difficulties",
                "metacognition",
                "calibration",
            ],
            "common_misconceptions": [
                "Believing that highlighting sentences and re-reading notes produces durable long-term conceptual retention.",
                "Assuming that a study technique that feels easy and smooth is more effective than one that feels challenging.",
                "Viewing testing merely as an evaluation tool to measure memory rather than a cognitive intervention that builds memory.",
            ],
        },
    },
    {
        "id": "44444444-4444-4444-4444-444444444444",
        "title": "Opportunity Cost and Comparative Advantage in Trade",
        "domain": "economics",
        "url": "https://www.econlib.org/library/Ricardo/ricP1.html",
        "content_markdown": """# Opportunity Cost and Comparative Advantage in Trade

One of the most profound and counterintuitive insights in social science is the principle of **Comparative Advantage**, formulated by classical economist David Ricardo in 1817. While intuition suggests that trade only benefits a party if they produce a good more cheaply than anyone else, economic logic demonstrates that mutual gains arise from differences in **Opportunity Cost**, not absolute efficiency.

## Absolute Advantage vs. Comparative Advantage

To understand Ricardo's insight, one must distinguish between two core concepts:
- **Absolute Advantage:** An individual, firm, or nation has an absolute advantage if it can produce a good using fewer resources (e.g., labor hours, raw materials) than another producer.
- **Comparative Advantage:** An individual, firm, or nation has a comparative advantage if it can produce a good at a **lower opportunity cost**—meaning it gives up fewer alternate goods or opportunities to make it.

Consider a simple two-person economy with a skilled software engineer and an intern:
- The senior engineer can build a web application in 10 hours and prepare deployment documentation in 2 hours.
- The intern takes 40 hours to build the application and 4 hours to prepare documentation.
The senior engineer holds an absolute advantage in both tasks. However, every time the engineer spends 2 hours writing documentation, they give up 0.2 of a completed web app. When the intern spends 4 hours writing documentation, they give up only 0.1 of a web app. The intern has a comparative advantage in documentation because their opportunity cost is half as large!

## The Production Possibility Frontier and Specialization

In graphical terms, an economy's capacity is represented by the **Production Possibility Frontier (PPF)**—the curve illustrating maximum feasible output combinations of two goods given available resources.
- Without specialization and trade, each producer's consumption is strictly bounded by their domestic PPF.
- When producers specialize exclusively in the good where their opportunity cost is lowest, total aggregate production in the economy increases.

## Determining Mutually Beneficial Terms of Trade

How do trading partners divide the surplus generated by specialization? Through the **Terms of Trade**—the exchange rate between goods.
- Trade is mutually beneficial if and only if the exchange price lies strictly between the opportunity costs of both producers.
- If the intern can produce documentation at an opportunity cost of 0.1 apps, and the engineer produces it at 0.2 apps, any agreed price between 0.1 and 0.2 apps per documentation packet leaves both parties strictly wealthier than working in isolation.

## The Counterintuitive Reality of Mutual Gains

The critical takeaway of comparative advantage is that international trade is not a zero-sum competition where an advanced economy harms itself by trading with a less developed partner, nor is it an act of exploitation where low-cost producers steal prosperity. Because comparative advantage is derived from relative tradeoffs rather than absolute productivity, every participant necessarily holds a comparative advantage in something. By specializing and trading, all parties are enabled to consume at points strictly outside their individual production frontiers.""",
        "rubric": {
            "core_concepts": [
                "Opportunity Cost Foundation",
                "Absolute vs Comparative Advantage",
                "Production Possibility Frontier (PPF)",
                "Mutually Beneficial Terms of Trade",
                "Gains from Specialization",
            ],
            "causal_claims": [
                "Differences in relative opportunity costs create mutual gains from trade even when one party holds an absolute advantage in all goods.",
                "Specializing in the good with the lowest relative opportunity cost maximizes total aggregate production across the combined economic system.",
                "Trading within the boundary set by each partner's opportunity costs enables all participants to consume outside their individual domestic PPF.",
                "Trade is not a zero-sum game; specialization transforms resource reallocation into net positive wealth creation.",
            ],
            "target_jargon": [
                "opportunity cost",
                "comparative advantage",
                "absolute advantage",
                "production possibility frontier",
                "terms of trade",
                "specialization",
            ],
            "common_misconceptions": [
                "Believing that a country with superior productivity in every sector has nothing to gain from trading with less efficient nations.",
                "Confusing lowest monetary cost or labor hour expenditure with comparative advantage.",
                "Assuming international trade is zero-sum where one trading partner's gain corresponds to an equal loss for the other.",
            ],
        },
    },
    {
        "id": "55555555-5555-5555-5555-555555555555",
        "title": "Epistemology: Justified True Belief and the Gettier Problem",
        "domain": "philosophy",
        "url": "https://plato.stanford.edu/entries/knowledge-analysis/",
        "content_markdown": """# Epistemology: Justified True Belief and the Gettier Problem

What does it mean to truly know something rather than merely having a lucky hunch or an unverified opinion? For over two millennia, Western epistemology relied on a celebrated definition traced back to Plato's *Theaetetus*: knowledge is **Justified True Belief (JTB)**. In 1963, a three-page paper by philosopher Edmund Gettier shattered this consensus, demonstrating that an agent can possess a belief that is both justified and true, yet fails to constitute genuine knowledge.

## The Classical Tripartite Definition (JTB)

Under the standard tripartite analysis, an agent $S$ knows proposition $P$ if and only if three conditions are satisfied:
1. **Belief Condition:** $S$ believes $P$. (You cannot know something you do not believe.)
2. **Truth Condition:** $P$ is true. (You cannot know a falsehood; you can only falsely believe it.)
3. **Justification Condition:** $S$ has adequate evidence or rational justification for believing $P$. (A lucky guess on a lottery ticket does not constitute knowledge, even if it happens to be true.)

For centuries, these three criteria were believed to be jointly necessary and sufficient. Justification appeared to be the vital ingredient that bridged subjective mental states and objective reality.

## The Gettier Counterexamples

Edmund Gettier devised brief, elegant thought experiments showing that justification and truth can coincide purely by **epistemic luck**.

### Case 1: The Job and the Ten Coins
Smith and Jones have applied for the same job. The company president tells Smith that Jones will be selected. Furthermore, Smith previously watched Jones count ten coins in his pocket. Smith therefore has strong evidence for the proposition:
- Proposition A: *Jones will get the job, and Jones has ten coins in his pocket.*
From Proposition A, Smith logically deduces:
- Proposition B: *The man who will get the job has ten coins in his pocket.*

Smith is fully justified in believing Proposition B based on his deductive reasoning. Unknown to Smith, however, the president changes his mind at the last moment and awards the job to Smith! And, unbeknownst to Smith himself, he happens to have exactly ten coins in his own coat pocket.

Is Proposition B true? Yes.
Does Smith believe Proposition B? Yes.
Was Smith justified in believing Proposition B? Yes, because he derived it validly from strong evidence.
Yet nobody would say Smith *knew* Proposition B was true. His belief was true purely by bizarre coincidence—a stroke of epistemic luck.

## The Root Problem: Epistemic Luck and False Lemmas

The Gettier problem proves that the link between an agent's justification and the truth of the state of affairs can be disconnected. Smith's justification was tethered to facts about Jones, but the truth of the proposition was made real by facts about Smith.

In response, contemporary epistemologists proposed modifications to the tripartite account:
- **No False Lemmas:** A belief is knowledge only if the agent's justification did not rely on any false premise along the inferential chain (Smith inferred B from the false premise that Jones would get the job).
- **Causal Theories:** A belief constitutes knowledge only if the fact that makes the belief true causally produced the agent's belief.
- **Truth-Tracking (Nozick):** Knowledge requires counterfactual sensitivity: if $P$ were false, the agent would not believe $P$; and if $P$ were true in nearby possible worlds, the agent would still believe $P$.

Gettier's insight fundamentally reshaped modern philosophy by proving that rational justification alone cannot completely inoculate a learner against chance.""",
        "rubric": {
            "core_concepts": [
                "The Tripartite Definition of Knowledge (JTB)",
                "Edmund Gettier's Counterexamples",
                "Epistemic Luck vs Genuine Justification",
                "Post-Gettier Conditions (No False Lemmas and Truth-Tracking)",
            ],
            "causal_claims": [
                "Coincidental alignment between rational justification and objective truth severs the necessary epistemic connection required for knowledge.",
                "Relying on a false premise (false lemma) in an inferential chain can produce a justified belief that happens to be true only by accident.",
                "Counterfactual truth-tracking ensures that an agent's belief is causally responsive to reality rather than grounded in fortuitous coincidence.",
            ],
            "target_jargon": [
                "epistemology",
                "justified true belief",
                "epistemic luck",
                "false lemma",
                "counterfactual sensitivity",
                "tripartite analysis",
            ],
            "common_misconceptions": [
                "Believing that whenever someone has reasonable justification and is proven correct, they possessed knowledge all along.",
                "Assuming Gettier counterexamples depend on bad faith, deceit, or cognitive defects in the believer.",
                "Thinking that justification must mean absolute Cartesian certainty rather than standard evidential warrant.",
            ],
        },
    },
]

