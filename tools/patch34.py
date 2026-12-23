# -*- coding: utf-8 -*-
import io

# ---------- dashboard_admin ----------
p = "app/templates/dashboard_admin.html"
s = io.open(p, encoding="utf-8").read()
old_y = "  yAxis: [{ type: 'value', splitLine:{lineStyle:{color:'#f1f5f9'}}, axisLabel:{color:'#94a3b8'} }],"
new_y = ("  yAxis: [\n"
         "    { type: 'value', name: '次数', nameTextStyle:{color:'#94a3b8',fontSize:11}, splitLine:{lineStyle:{color:'#f1f5f9'}}, axisLabel:{color:'#94a3b8'} },\n"
         "    { type: 'value', name: '红花', nameTextStyle:{color:'#f87171',fontSize:11}, splitLine:{show:false}, axisLabel:{color:'#fca5a5'} }\n"
         "  ],")
assert old_y in s
s = s.replace(old_y, new_y, 1)
old_bar = "{ name:'小红花', type:'bar', barWidth:10, itemStyle:{color:'#fca5a5', borderRadius:[4,4,0,0]}, data: trend.map(function(x){return x.flowers}) }"
new_bar = "{ name:'小红花', type:'bar', yAxisIndex:1, barWidth:10, itemStyle:{color:'#fca5a5', borderRadius:[4,4,0,0]}, data: trend.map(function(x){return x.flowers}) }"
assert old_bar in s
s = s.replace(old_bar, new_bar, 1)
s = s.replace("cqChart('trendChart', {\n  tooltip: { trigger: 'axis' },",
              "cqChart('trendChart', {\n  grid: { left: 12, right: 18, top: 40, bottom: 8, containLabel: true },\n  tooltip: { trigger: 'axis' },", 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("dashboard_admin ok")

# ---------- statistics ----------
p = "app/templates/statistics.html"
s = io.open(p, encoding="utf-8").read()
old_y = "  yAxis: { type: 'value', splitLine:{lineStyle:{color:'#f1f5f9'}}, axisLabel:{color:'#94a3b8'} },"
new_y = ("  yAxis: [\n"
         "    { type: 'value', name: '次数', nameTextStyle:{color:'#94a3b8',fontSize:11}, splitLine:{lineStyle:{color:'#f1f5f9'}}, axisLabel:{color:'#94a3b8'} },\n"
         "    { type: 'value', name: '红花', nameTextStyle:{color:'#f87171',fontSize:11}, splitLine:{show:false}, axisLabel:{color:'#fca5a5'} }\n"
         "  ],")
assert old_y in s
s = s.replace(old_y, new_y, 1)
old_bar = "{ name:'小红花', type:'bar', barWidth:9, itemStyle:{color:'#fca5a5',borderRadius:[3,3,0,0]}, data: trend.map(function(x){return x.flowers}) }"
new_bar = "{ name:'小红花', type:'bar', yAxisIndex:1, barWidth:9, itemStyle:{color:'#fca5a5',borderRadius:[3,3,0,0]}, data: trend.map(function(x){return x.flowers}) }"
assert old_bar in s
s = s.replace(old_bar, new_bar, 1)
s = s.replace("cqChart('trendChart', {\n  tooltip: { trigger: 'axis' },",
              "cqChart('trendChart', {\n  grid: { left: 12, right: 18, top: 40, bottom: 8, containLabel: true },\n  tooltip: { trigger: 'axis' },", 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("statistics ok")

# ---------- student_stats: by_l1 固定五育 ----------
p = "app/services/stats_service.py"
s = io.open(p, encoding="utf-8").read()
marker = 'def student_stats('
i = s.find(marker)
j = s.find('return {', i)
seg = s[i:j]
print("has by_l1 in seg:", "by_l1" in seg)
