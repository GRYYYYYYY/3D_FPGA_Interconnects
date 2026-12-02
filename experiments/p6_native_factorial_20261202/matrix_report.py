from study import *
rows=table(P/'factor_cells.csv')
out=['# 同一 COFFE 母架构的四格原生实测','',
'| 格点 | FC 与宽度 | 原生源数 | IPIN 数 | 源×IPIN | distinct cells 逐源去重后合计 | RR nodes | RR edges | CHANX / CHANY / CHANZ | IPIN 平均入度 | native map 维度 |',
'|---|---|---:|---:|---:|---:|---:|---:|---|---:|---|']
for r in rows:
    out.append('| '+' | '.join([r['case'],'母架构 Fc，W=300',r['sources'],r['ipins'],r['source_ipin'],r['distinct_sum'],r['nodes'],r['edges'],
        ' / '.join(r[k] for k in ('chanx','chany','chanz')),f"{float(r['avg_ipin_indegree']):.3f}",r['map_dimensions']])+' |')
out+=['','native map 六维按源层、目标层、通道类型、段、dx、dy 排列。维度从写出的原生 Cap’n Proto map 中读取。distinct cells 来自独立 dense CPU capture 的每源有效候选坐标；跨源重复坐标分别计数。所有格点共用 placement payload SHA256 '+rows[0]['placement_sha']+'。','',
'**计数上两因子完全交叉，物理上存在混杂。** 固定段族时，两档 IPIN 的通道几何和通道到通道边完全一致；源的物理身份与顺序也相同。匹配通道按方向、坐标范围、track、段和类型，比较边的端点和开关名称，并保留重边。切换段族时，两档 IPIN 内的引脚坐标和 tile/pin 定义相同，平面路由图却从 388,640 条通道边变为 618,112 条；L4-only 独有 382,059 条，L4/L16 独有 611,531 条。源数变化同时引入段终结/填表工作、不同的源位置与搜索负载。157 个空闲站点的变化还引起总 RR 节点、边与引脚平均入度变化。','',
'[四格 CSV](factor_cells.csv) · [边多重集合差异](edge_differences.csv) · [逐源 distinct 与物理位置](graph_controls.json) · [放置约束](anchor.constraints)']
assert len(set(r['placement_sha'] for r in rows))==1
(P/'P6_FACTORIAL_MATRIX.md').write_text('\n'.join(out)+'\n')
