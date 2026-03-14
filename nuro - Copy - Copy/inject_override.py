import re

override_script = """
    <!-- === ADHD FEATURE OVERRIDE - GUARANTEED CLICK FUNCTIONS === -->
    <script>
    var _pts = 0, _focusOn = false, _mTimer = null;

    function toggleFocusMode() {
        _focusOn = !_focusOn;
        var btn = document.getElementById('focusToggle');
        var cards = document.querySelectorAll('.section-card');
        var layout = document.querySelector('.layout-container');
        if (_focusOn) {
            if(btn){btn.textContent='\\u{1F3E0} Disable Focus Mode';btn.style.background='#ef4444';}
            document.body.style.background='#0a0f1e';
            if(layout)layout.style.gap='40px';
            cards.forEach(function(c,i){
                c.style.transition='all 0.4s ease';
                if(i===0||i===3){c.style.opacity='0.08';c.style.filter='blur(4px) grayscale(1)';c.style.pointerEvents='none';}
                else{c.style.boxShadow='0 0 50px rgba(99,102,241,0.6)';c.style.transform='scale(1.01)';}
            });
            addLog('Focus Mode ON - distractions removed!');
        } else {
            if(btn){btn.textContent='Enable Focus Mode';btn.style.background='#6366f1';}
            document.body.style.background='var(--bg-light,#f1f5f9)';
            if(layout)layout.style.gap='24px';
            cards.forEach(function(c){c.style.transition='all 0.4s ease';c.style.opacity='1';c.style.filter='';c.style.pointerEvents='';c.style.boxShadow='';c.style.transform='';});
            addLog('Focus Mode OFF.');
        }
    }

    function startMicroSession(minutes) {
        if(_mTimer)clearInterval(_mTimer);
        var disp=document.getElementById('microTimerDisplay');
        var cont=document.getElementById('microLearningTimer');
        if(!disp||!cont){alert('Timer element not found. Please reload.');return;}
        cont.style.display='block';
        addLog(minutes+'m Micro Learning session started! Stay focused.');
        var secs=minutes*60;
        function tick(){
            var m=Math.floor(secs/60),s=secs%60;
            disp.textContent=(m<10?'0'+m:m)+':'+(s<10?'0'+s:s);
            if(secs<=0){clearInterval(_mTimer);cont.style.display='none';addLog('Session complete! Well done!');updatePoints(50);return;}
            secs--;
        }
        tick();_mTimer=setInterval(tick,1000);
    }

    function startTutorHelp() {
        var lab=document.getElementById('aiTutorLab');
        if(lab){
            lab.scrollIntoView({behavior:'smooth',block:'center'});
            lab.style.border='3px solid #10b981';
            lab.style.boxShadow='0 0 30px rgba(16,185,129,0.5)';
            lab.style.transition='all 0.3s ease';
            setTimeout(function(){lab.style.border='';lab.style.boxShadow='';},3000);
        }
        addLog('Tutor: Step 1 - Read. Step 2 - Break it down. Step 3 - Solve!');
        updatePoints(10);
    }

    function updatePoints(amount) {
        _pts+=amount;
        var el=document.getElementById('rewardPoints'),v=document.getElementById('pointsValue');
        if(!el||!v)return;
        el.style.display='flex';v.textContent=_pts;
        addLog('+'+amount+' pts! Total: '+_pts+' pts');
        el.style.transform='scale(1.2)';
        setTimeout(function(){el.style.transform='scale(1)';},400);
    }

    function addLog(msg) {
        var log=document.getElementById('log');
        if(!log)return;
        var e=document.createElement('div');
        e.style.padding='4px 0';
        e.style.borderBottom='1px solid #e2e8f0';
        e.textContent='['+new Date().toLocaleTimeString()+'] '+msg;
        log.insertBefore(e,log.firstChild);
        while(log.children.length>5)log.removeChild(log.lastChild);
    }

    function closeBreakModal() {
        var m=document.getElementById('breakModal');
        if(m)m.style.display='none';
    }
    <\\/script>
"""

override_script = override_script.replace('<\\/', '</')

with open('templates/index.html', 'r', encoding='utf-8') as f:
    content = f.read()

# Remove any previous override block
content = re.sub(r'\s*<!-- === ADHD FEATURE OVERRIDE.*?</script>', '', content, flags=re.DOTALL)

# Inject before </body>
if '</body>' in content:
    content = content.replace('</body>', override_script + '\n</body>')
    print("SUCCESS: Injected before </body>")
else:
    content += override_script
    print("SUCCESS: Appended at end")

with open('templates/index.html', 'w', encoding='utf-8') as f:
    f.write(content)

print("Done. File saved.")
