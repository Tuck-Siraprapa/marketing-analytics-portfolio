def render(r, path):
    base, new = r['held_out']
    def bar(label, val, color):
        return f'<div class="bar"><span>{label}</span><div><i style="width:{val:.3%};background:{color}"></i></div><b>{val:.1%}</b></div>'
    def panel(key, label):
        return f'<section><h3>{label}</h3>'+bar('Baseline',base[key]['accuracy'],'#8394a7')+bar('Revised',new[key]['accuracy'],'#007b70')+'</section>'
    rows = ''.join(f"""<tr><td>{name}</td><td>{s['correct']}/{s['n']}</td><td>{s['review']}</td>
        <td>{s['p95_ms']:.1f} ms</td><td>{'Alert' if s['monitor']['drift'] else 'Clear'}</td></tr>"""
        for name,s in zip(['Baseline · normal','Baseline · dim','Revised · dim'],r['replay']))
    path.write_text(f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>DigitOps | Model release report</title>
<style>
body{{margin:0;background:#edf2f4;color:#142d43;font:16px/1.5 system-ui}}
main{{max-width:860px;margin:auto;background:white;padding:5%}}header{{background:#10293e;color:white;padding:5%}}
small{{letter-spacing:.12em;font-weight:bold;color:#83e3ce}}h1{{font-size:clamp(27px,4vw,44px);line-height:1.12;margin:.5em 0}}
p{{margin:.6em 0}}h2{{font-size:21px;margin:1.4em 0 .3em}}h3{{margin:0 0 10px;font-size:16px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px;margin:16px 0}}
section{{background:#f1f6f8;padding:16px}}.bar{{display:grid;grid-template-columns:70px 1fr 50px;gap:8px;font-size:14px;align-items:center;margin:7px 0}}
.bar div{{background:#dde5ea}}i{{display:block;height:11px}}b{{text-align:right}}table{{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}}
td,th{{padding:10px 4px;text-align:right;border-bottom:1px solid #d5dfe4}}td:first-child,th:first-child{{text-align:left}}
aside{{border-left:4px solid #d19a38;padding:12px 16px;background:#fff7e8;margin:20px 0}}
footer{{font-size:13px;color:#496070;margin-top:20px}}@media(max-width:520px){{table{{font-size:12px}}}}
</style><main><header><small>DIGITOPS &nbsp; / &nbsp; LOCAL MLOPS CASE STUDY</small>
<h1>When the scanner went dim</h1><p>A simulated drop in brightness cut digit recognition accuracy to {base['dim']['accuracy']:.1%}.
Normalizing each image and retraining with dim examples brought it back to {new['dim']['accuracy']:.1%}.</p></header>
<h2>Did the fix generalize?</h2><p>Accuracy on the same 360 held-out images under two lighting conditions.</p>
<div class="grid">{panel('dim','Dim scans')}{panel('normal','Normal scans')}</div>
<p>Dim-scan macro F1 rose from {base['dim']['macro_f1']:.3f} to {new['dim']['macro_f1']:.3f}. Each digit counts equally in this measure. Release decisions used validation data only.</p>
<h2>What the API saw during the drill</h2>
<table><tr><th>Replay</th><th>Correct</th><th>Review</th><th>p95</th><th>Drift</th></tr>{rows}</table>
<footer>359 validation images replayed three times over local HTTP with four concurrent clients. Review counts predictions below 70% confidence. Latency includes the local round trip.</footer>
<aside><strong>Keep the scanner alert open.</strong> Accuracy recovered while input brightness remained abnormal. Investigate the scanner and check fresh labels before changing alert thresholds.</aside>
<h2>Release checks</h2><p>The gate rejected an unchanged model and accepted the revised one. The service switched back to the previous version, reproduced a known prediction and restored the new version. An invalid request returned HTTP 422.</p>
<footer>Siraprapa Sanpa-arsa · Independent portfolio demonstration<br>scikit-learn digits · 1,078 training images · simulated fault · no live customer traffic or cloud deployment<br>Model IDs &nbsp; {r['baseline'][:12]} → {r['candidate'][:12]}</footer></main></html>""",encoding='utf8')
