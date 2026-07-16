document.addEventListener("DOMContentLoaded", async () => {
    // UI Elements
    const repoSelect = document.getElementById("repo-select");
    const searchInput = document.getElementById("node-search");
    const statsDiv = document.getElementById("graph-stats");
    const detailsPanel = document.getElementById("details-panel");
    const canvas = document.getElementById("graph");
    const context = canvas.getContext("2d");
    
    // Details Panel
    const nName = document.getElementById("node-name");
    const nType = document.getElementById("node-type");
    const nFile = document.getElementById("node-file");
    const nDoc = document.getElementById("node-docstring");

    // Modal Elements
    const modalOverlay = document.getElementById("modal-overlay");
    const indexModal = document.getElementById("index-modal");
    const analyzeModal = document.getElementById("analyze-modal");
    const reportModal = document.getElementById("report-modal");
    const anzRepoSelect = document.getElementById("anz-repo");
    
    // Graph State
    let width = document.getElementById("graph-container").clientWidth;
    let height = document.getElementById("graph-container").clientHeight;
    let currentNodes = [];
    let currentLinks = [];
    let globalSimulation = null;
    let currentTransform = d3.zoomIdentity;
    let focusedNode = null;
    let hoveredNode = null;
    let connectedNodes = new Set();
    let connectedLinks = new Set();

    // Canvas Resize
    function resizeCanvas() {
        width = document.getElementById("graph-container").clientWidth;
        height = document.getElementById("graph-container").clientHeight;
        
        // Handle high-DPI displays
        const dpr = window.devicePixelRatio || 1;
        canvas.width = width * dpr;
        canvas.height = height * dpr;
        context.scale(dpr, dpr);
        if(globalSimulation) drawCanvas();
    }
    window.addEventListener("resize", resizeCanvas);
    resizeCanvas();

    // Node Colors
    function getNodeColor(d) {
        if (d.isFileNode) return '#38bdf8';
        return d.type === 'CLASS' ? '#c084fc' : '#94a3b8';
    }

    // Modal Logic
    window.closeModals = () => {
        modalOverlay.classList.add("hidden");
        indexModal.classList.add("hidden");
        analyzeModal.classList.add("hidden");
        reportModal.classList.add("hidden");
    };
    
    document.getElementById("btn-index").addEventListener("click", () => {
        modalOverlay.classList.remove("hidden");
        indexModal.classList.remove("hidden");
    });
    
    document.getElementById("btn-analyze").addEventListener("click", () => {
        modalOverlay.classList.remove("hidden");
        analyzeModal.classList.remove("hidden");
        // Sync repo select
        anzRepoSelect.innerHTML = repoSelect.innerHTML;
        anzRepoSelect.value = repoSelect.value;
    });

    // Handle Index Submit
    document.getElementById("index-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const name = document.getElementById("idx-name").value;
        const path = document.getElementById("idx-path").value;
        const submitBtn = document.getElementById("idx-submit");
        submitBtn.textContent = "Indexing...";
        submitBtn.disabled = true;

        try {
            await fetch("/api/v1/index", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ repo_url: name, name: name, repo_path: path, language: "python" })
            });
            alert("Indexing finished successfully!");
            closeModals();
            loadRepositories(); // refresh list
        } catch (err) {
            alert("Indexing failed. See console.");
            console.error(err);
        } finally {
            submitBtn.textContent = "Start Indexing";
            submitBtn.disabled = false;
        }
    });

    // Handle Analyze Submit
    document.getElementById("analyze-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const repo_id = document.getElementById("anz-repo").value;
        const prompt = document.getElementById("anz-issue").value;
        const submitBtn = document.getElementById("anz-submit");
        
        if (!repo_id) { alert("Please select a repository."); return; }
        
        const selectElem = document.getElementById("anz-repo");
        const repo_url = selectElem.options[selectElem.selectedIndex].dataset.url;
        
        submitBtn.textContent = "Analyzing... (This takes a moment)";
        submitBtn.disabled = true;

        try {
            const res = await fetch("/api/v1/analyze", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ repo_url: repo_url, issue_url: `local-issue-${Date.now()}`, issue_text: prompt })
            });
            const data = await res.json();
            
            // Construct markdown content
            let markdownContent = `# Architecture Plan\n\n`;
            if (data.intent) markdownContent += `**Detected Intent:** ${data.intent}\n\n---\n\n`;
            if (data.conventions) markdownContent += `## Repository Conventions\n\n\`\`\`json\n${JSON.stringify(data.conventions, null, 2)}\n\`\`\`\n\n---\n\n`;
            if (data.mined_patterns) markdownContent += `## Mined Patterns\n\n\`\`\`json\n${JSON.stringify(data.mined_patterns, null, 2)}\n\`\`\`\n\n---\n\n`;
            if (data.architecture_summary) markdownContent += `## Architecture Summary\n\n${data.architecture_summary}\n\n---\n\n`;
            if (data.contribution_roadmap) markdownContent += `## Implementation Roadmap\n\n${data.contribution_roadmap}\n\n---\n\n`;
            if (data.implementation_roadmap) markdownContent += `## Implementation Roadmap\n\n${data.implementation_roadmap}\n\n---\n\n`;
            if (data.risk_assessment) markdownContent += `## Risk Assessment\n\n\`\`\`json\n${JSON.stringify(data.risk_assessment, null, 2)}\n\`\`\`\n\n`;

            // Display in Report Modal
            const reportContent = document.getElementById("report-content");
            reportContent.innerHTML = marked.parse(markdownContent);
            
            // Setup Download Button
            const downloadBtn = document.getElementById("btn-download-report");
            downloadBtn.onclick = () => {
                const blob = new Blob([markdownContent], { type: 'text/markdown' });
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `architecture_plan_${Date.now()}.md`;
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                URL.revokeObjectURL(url);
            };

            closeModals();
            modalOverlay.classList.remove("hidden");
            reportModal.classList.remove("hidden");
        } catch (err) {
            alert("Analysis failed. See console.");
            console.error(err);
        } finally {
            submitBtn.textContent = "Generate Architecture Plan";
            submitBtn.disabled = false;
        }
    });

    // 1. Fetch Repositories
    async function loadRepositories() {
        try {
            const res = await fetch("/api/v1/repositories");
            const repos = await res.json();
            
            repoSelect.innerHTML = '<option value="" disabled selected>Select a repository...</option>';
            repos.forEach(repo => {
                const opt = document.createElement("option");
                opt.value = repo.id;
                opt.textContent = repo.name;
                opt.dataset.url = repo.url;
                repoSelect.appendChild(opt);
            });
        } catch (err) {
            console.error("Failed to load repositories", err);
            repoSelect.innerHTML = '<option value="" disabled>Error loading repositories</option>';
        }
    }
    loadRepositories();

    // 2. Fetch Graph Data
    repoSelect.addEventListener("change", async (e) => {
        const repoId = e.target.value;
        if (!repoId) return;

        statsDiv.textContent = "Loading graph data...";
        detailsPanel.classList.add("hidden");
        searchInput.disabled = true;

        try {
            const res = await fetch(`/api/v1/graph/${repoId}`);
            const data = await res.json();
            
            transformDataToHierarchy(data.nodes, data.links);
            statsDiv.textContent = `${currentNodes.length} nodes | ${currentLinks.length} connections (Canvas)`;
            searchInput.disabled = false;
            
            renderGraph();
        } catch (err) {
            console.error("Failed to load graph", err);
            statsDiv.textContent = "Error loading graph data.";
        }
    });

    function transformDataToHierarchy(rawNodes, rawLinks) {
        currentNodes = [];
        currentLinks = [];
        
        const files = new Set();
        const nodeMap = new Map();
        
        rawNodes.forEach(n => {
            if (n.file) files.add(n.file);
            nodeMap.set(n.id, n);
            currentNodes.push(n);
        });
        
        files.forEach(f => {
            const fileNode = { id: f, name: f, type: 'FILE', file: f, isFileNode: true, docstring: "Virtual node grouping all components in this file." };
            currentNodes.push(fileNode);
            nodeMap.set(f, fileNode);
        });
        
        rawNodes.forEach(n => {
            if (n.file) {
                currentLinks.push({ source: n.id, target: n.file, type: 'PARENT' });
            }
        });
        
        rawLinks.forEach(l => {
            currentLinks.push({ source: l.source, target: l.target, type: l.type });
        });
        
        const fileEdges = new Set();
        rawLinks.forEach(l => {
            const srcNode = nodeMap.get(l.source);
            const tgtNode = nodeMap.get(l.target);
            if (srcNode && tgtNode && srcNode.file && tgtNode.file && srcNode.file !== tgtNode.file) {
                const edgeKey = `${srcNode.file}->${tgtNode.file}`;
                if (!fileEdges.has(edgeKey)) {
                    fileEdges.add(edgeKey);
                    currentLinks.push({ source: srcNode.file, target: tgtNode.file, type: 'FILE_CALL' });
                }
            }
        });
    }

    // 3. Search Logic
    searchInput.addEventListener("input", (e) => {
        const term = e.target.value.toLowerCase();
        if (!term) { resetFocus(); return; }

        const match = currentNodes.find(n => n.name.toLowerCase().includes(term));
        if (match) focusNode(match);
    });

    function resetFocus() {
        focusedNode = null;
        connectedNodes.clear();
        connectedLinks.clear();
        detailsPanel.classList.add("hidden");
        if (globalSimulation) globalSimulation.alpha(0.3).restart();
        drawCanvas();
    }

    function focusNode(d) {
        focusedNode = d;
        connectedNodes.clear();
        connectedLinks.clear();

        connectedNodes.add(d.id);
        
        currentLinks.forEach(l => {
            if (l.source.id === d.id || l.target.id === d.id) {
                connectedLinks.add(l);
                connectedNodes.add(l.source.id);
                connectedNodes.add(l.target.id);
            }
        });
        
        if (d.isFileNode) {
            currentLinks.forEach(l => {
                if (l.type === 'PARENT' && l.target.id === d.id) {
                    connectedNodes.add(l.source.id);
                    connectedLinks.add(l);
                }
            });
        }

        // Update Details Panel
        nName.textContent = d.name;
        nType.textContent = d.type;
        nType.className = `badge ${d.type}`;
        nFile.textContent = d.file;
        nDoc.textContent = d.docstring ? d.docstring : "No docstring available.";
        detailsPanel.classList.remove("hidden");
        
        if (globalSimulation) globalSimulation.alpha(0.5).restart();
        drawCanvas();
    }

    // D3 Canvas Engine
    function drawCanvas() {
        context.save();
        context.clearRect(0, 0, width, height);
        context.translate(currentTransform.x, currentTransform.y);
        context.scale(currentTransform.k, currentTransform.k);

        const isFocusing = focusedNode !== null;

        // Draw Links
        currentLinks.forEach(d => {
            const isHighlighted = connectedLinks.has(d);
            
            // Skip faded nodes entirely if focusing to save rendering time and give true isolation
            if (isFocusing && !isHighlighted) return;

            context.beginPath();
            context.moveTo(d.source.x, d.source.y);
            context.lineTo(d.target.x, d.target.y);
            
            if (d.type === 'FILE_CALL') {
                context.strokeStyle = isHighlighted ? 'rgba(56, 189, 248, 1)' : 'rgba(56, 189, 248, 0.2)';
                context.lineWidth = 2 / currentTransform.k;
            } else if (d.type === 'PARENT') {
                context.strokeStyle = 'rgba(255, 255, 255, 0.1)';
                context.lineWidth = 0.5 / currentTransform.k;
                context.setLineDash([2, 2]);
            } else {
                context.strokeStyle = isHighlighted ? 'rgba(255, 255, 255, 0.8)' : 'rgba(148, 163, 184, 0.2)';
                context.lineWidth = 1 / currentTransform.k;
            }
            
            context.stroke();
            context.setLineDash([]);
        });

        // Draw Nodes
        currentNodes.forEach(d => {
            const isHighlighted = connectedNodes.has(d.id);
            const isHovered = hoveredNode && hoveredNode.id === d.id;
            
            if (isFocusing && !isHighlighted) return; // Skip faded completely
            
            const r = d.isFileNode ? 15 : 4;
            
            context.beginPath();
            context.arc(d.x, d.y, r, 0, 2 * Math.PI, false);
            context.fillStyle = getNodeColor(d);
            context.fill();
            
            if (d.isFileNode) {
                context.lineWidth = 2 / currentTransform.k;
                context.strokeStyle = '#38bdf8';
                context.stroke();
            } else {
                context.lineWidth = 1 / currentTransform.k;
                context.strokeStyle = '#fff';
                context.stroke();
            }
            
            // Draw text
            if (d.isFileNode || isHovered || (isFocusing && isHighlighted)) {
                context.font = d.isFileNode ? "12px Inter" : "10px Inter";
                context.fillStyle = d.isFileNode ? '#38bdf8' : '#f8fafc';
                context.fillText(d.name, d.x + r + 4, d.y + 4);
            }
        });

        context.restore();
    }

    function renderGraph() {
        // Dynamic isolation force
        function isolationForce(alpha) {
            if (!focusedNode) return;
            currentNodes.forEach(d => {
                if (d.id === focusedNode.id) return;
                if (focusedNode.isFileNode && d.type !== 'FILE' && d.file === focusedNode.id) return;
                
                const dx = d.x - focusedNode.x;
                const dy = d.y - focusedNode.y;
                const dist = Math.sqrt(dx*dx + dy*dy) || 1;
                
                if (dist < 800) {
                    const push = (800 - dist) / 800 * alpha * 2;
                    d.vx += (dx / dist) * push;
                    d.vy += (dy / dist) * push;
                }
            });
        }

        // Force Simulation
        globalSimulation = d3.forceSimulation(currentNodes)
            .alphaMin(0.05)
            .velocityDecay(0.6)
            .force("link", d3.forceLink(currentLinks).id(d => d.id).distance(l => {
                if (l.type === 'PARENT') return 15;
                if (l.type === 'FILE_CALL') return 150;
                return 40;
            }).strength(l => l.type === 'PARENT' ? 1.5 : 0.1))
            .force("charge", d3.forceManyBody().strength(d => d.isFileNode ? -300 : -20))
            .force("center", d3.forceCenter(width / 2, height / 2))
            .force("collide", d3.forceCollide().radius(d => d.isFileNode ? 18 : 6).iterations(2))
            .force("isolate", isolationForce)
            .on("tick", drawCanvas);

        // Zoom Behavior
        d3.select(canvas).call(d3.zoom()
            .scaleExtent([0.1, 8])
            .on("zoom", (event) => {
                currentTransform = event.transform;
                drawCanvas();
            }));

        // Interaction Hit Detection
        d3.select(canvas).on("mousemove", (event) => {
            const [mouseX, mouseY] = d3.pointer(event);
            const x = currentTransform.invertX(mouseX);
            const y = currentTransform.invertY(mouseY);
            
            const node = globalSimulation.find(x, y, 20 / currentTransform.k);
            
            if (node !== hoveredNode) {
                hoveredNode = node;
                canvas.style.cursor = node ? 'pointer' : 'grab';
                drawCanvas();
            }
        });

        d3.select(canvas).on("click", (event) => {
            if (hoveredNode) {
                focusNode(hoveredNode);
                // Fly camera
                const transform = d3.zoomIdentity.translate(width/2, height/2).scale(1.5).translate(-hoveredNode.x, -hoveredNode.y);
                d3.select(canvas).transition().duration(750).call(d3.zoom().transform, transform);
            } else {
                resetFocus();
            }
        });
    }
});
