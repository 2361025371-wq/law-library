"""Source-preserving presentation for legacy indexes containing Word contents."""
from collections import Counter
from parsing import compact,contents_span,HEADING,heading_key,heading_title


def has_contents_marker(units):
    return any(compact(line)=='目录' for unit in units for line in unit['content'].splitlines())


def reader_presentation(units,outline):
    flat=[]
    for unit in units:
        flat.extend({'text':line,'unit':unit,'line':index} for index,line in enumerate(unit['content'].splitlines()))
    span=contents_span(flat)
    if not span:return {}
    start,end=span
    entries=[row for row in flat[start:end] if HEADING.match(row['text'])]
    if not entries:return {}
    counts=Counter(compact(heading_title(row['text'])) for row in entries)
    removed={};overrides={};sections=[];targets=[];position=end
    for row in flat[start:end]:removed.setdefault(row['unit']['id'],set()).add(row['line'])
    for entry in entries:
        key=heading_key(entry['text']);bare=compact(heading_title(entry['text']))
        hit=next((i for i in range(position,len(flat)) if heading_key(flat[i]['text'])==key or counts[bare]==1 and compact(flat[i]['text'])==bare),None)
        if hit is None:return {}
        position=hit+1;row=flat[hit];unit=row['unit'];lines=unit['content'].splitlines()
        if unit['kind']=='heading' and len(lines)==1:
            section={'unit_id':unit['id'],'anchor_id':unit['id'],'ordinal':unit['ordinal'],'label':entry['text']}
        else:
            # Only move a standalone edge line. Never split substantive prose or
            # guess whether a chapter reference inside an article is a heading.
            before=not any(line.strip() for line in lines[:row['line']])
            after=not any(line.strip() for line in lines[row['line']+1:])
            if not before and not after:return {}
            section={'unit_id':unit['id'],'anchor_id':unit['id']+'-reader-heading-'+str(len(sections)+1),
                     'ordinal':unit['ordinal'],'label':entry['text'],'placement':'before' if before else 'after'}
            sections.append(section);removed.setdefault(unit['id'],set()).add(row['line'])
        targets.append((entry,section))
    hidden=[]
    for unit in units:
        excluded=removed.get(unit['id'])
        if excluded is None:continue
        content='\n'.join(line for index,line in enumerate(unit['content'].splitlines()) if index not in excluded)
        overrides[unit['id']]=content
        if not content.strip():hidden.append(unit['id'])
    toc_ids={row['unit']['id'] for row in flat[start:end] if row['unit']['id'] in hidden}
    navigation=[dict(item) for item in outline if item['unit_id'] not in toc_ids]
    navigation.extend({'unit_id':section['anchor_id'],'ordinal':section['ordinal'],'label':section['label']} for section in sections)
    navigation.sort(key=lambda item:item['ordinal'])
    redirects={entry['unit']['id']:section['anchor_id'] for entry,section in targets if entry['unit']['id'] in toc_ids}
    redirects.update({section['unit_id']:section['anchor_id'] for section in sections if section['unit_id'] in hidden})
    return {'hidden_units':hidden,'unit_overrides':overrides,'sections':sections,'outline':navigation,'redirects':redirects}
