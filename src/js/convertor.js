class Convertor {
  constructor(jsonBlocks = [], extractorsMap = {}) {
    this.jsonBlocks = Array.isArray(jsonBlocks) ? jsonBlocks : [];
    this.extractors = extractorsMap;
  }

  static unquoteYaml(val) {
    val = (val ?? '').trim();
    if ((val.startsWith("'") && val.endsWith("'")) || (val.startsWith('"') && val.endsWith('"'))) {
      return val.slice(1, -1);
    }
    return val;
  }

  static escapeHtml(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
  }

  static linkRid(id) {
    const safeId = Convertor.escapeHtml(id);
    return `<a class="rid-link" href="#rid-${safeId}" data-target="rid-${safeId}">${safeId}</a>`;
  }

  static getIndent(line) {
    const m = line.match(/^([ \t]*)/);
    return m ? m[1].length : 0;
  }

  static parseYamlNode(lines, startIdx, minIndent) {
    let i = startIdx;
    while (i < lines.length && !lines[i].trim()) i++;
    if (i >= lines.length) return { value: null, nextIndex: i };

    const firstIndent = Convertor.getIndent(lines[i]);
    if (firstIndent < minIndent) return { value: null, nextIndex: i };

    const isArray = /^\s*-\s+/.test(lines[i]);
    if (isArray) {
      const arr = [];
      while (i < lines.length) {
        if (!lines[i].trim()) { i++; continue; }
        const indent = Convertor.getIndent(lines[i]);
        if (indent < firstIndent) break;
        if (indent > firstIndent) { i++; continue; }

        const itemMatch = lines[i].match(/^\s*-\s*(.*)$/);
        if (!itemMatch) break;

        const rest = itemMatch[1].trim();
        i++;

        const itemLines = [];
        if (rest) {
          itemLines.push(' '.repeat(firstIndent + 2) + rest);
        }
        while (i < lines.length) {
          if (!lines[i].trim()) { itemLines.push(lines[i]); i++; continue; }
          const nextIndent = Convertor.getIndent(lines[i]);
          if (nextIndent <= firstIndent) break;
          itemLines.push(lines[i]);
          i++;
        }

        if (itemLines.length) {
          const parsedItem = Convertor.parseYamlNode(itemLines, 0, 0);
          arr.push(parsedItem.value);
        } else {
          arr.push(null);
        }
      }
      return { value: arr, nextIndex: i };
    }

    const obj = {};
    while (i < lines.length) {
      if (!lines[i].trim()) { i++; continue; }
      const indent = Convertor.getIndent(lines[i]);
      if (indent < firstIndent) break;
      if (indent > firstIndent) { i++; continue; }

      const kvMatch = lines[i].match(/^\s*([^:\s][^:]*?)\s*:\s*(.*)$/);
      if (!kvMatch) { i++; continue; }

      const rawKey = kvMatch[1].trim();
      const inlineVal = kvMatch[2].trim();
      i++;

      let nextNonEmpty = i;
      while (nextNonEmpty < lines.length && !lines[nextNonEmpty].trim()) nextNonEmpty++;

      const hasChildren = nextNonEmpty < lines.length && Convertor.getIndent(lines[nextNonEmpty]) > indent;

      let fieldVal;
      if (hasChildren) {
        const childIndent = Convertor.getIndent(lines[nextNonEmpty]);
        const childParsed = Convertor.parseYamlNode(lines, nextNonEmpty, childIndent);
        fieldVal = childParsed.value;
        i = childParsed.nextIndex;
      } else if (inlineVal === '[]') {
        fieldVal = [];
      } else if (inlineVal === '{}') {
        fieldVal = {};
      } else if (inlineVal.startsWith('{') && inlineVal.endsWith('}')) {
        const flowObj = {};
        const inner = inlineVal.slice(1, -1);
        for (const part of inner.split(',')) {
          const colonIdx = part.indexOf(':');
          if (colonIdx !== -1) {
            const fk = part.slice(0, colonIdx).trim();
            const fv = Convertor.unquoteYaml(part.slice(colonIdx + 1));
            if (fk) flowObj[fk] = fv;
          }
        }
        fieldVal = flowObj;
      } else {
        fieldVal = Convertor.unquoteYaml(inlineVal);
      }

      if (Object.prototype.hasOwnProperty.call(obj, rawKey)) {
        if (!Array.isArray(obj[rawKey])) {
          obj[rawKey] = [obj[rawKey]];
        }
        obj[rawKey].push(fieldVal);
      } else {
        obj[rawKey] = fieldVal;
      }
    }

    return { value: obj, nextIndex: i };
  }

  static sectionToJson(rid, rawClass, blockLines) {
    const cls = (rawClass || '').replace(/ScriptLine/g, '').trim();
    const parsed = Convertor.parseYamlNode(blockLines, 0, 0);
    const root = (parsed.value && typeof parsed.value === 'object' && !Array.isArray(parsed.value))
      ? parsed.value
      : {};

    const data = (root.data && typeof root.data === 'object') ? root.data : root;
    return {
      rid,
      class: cls,
      data
    };
  }

  static parseAssetToJsonBlocks(text) {
    const lines = text.split(/\r?\n/);
    const blocks = [];

    let currentRid = null;
    let currentClass = null;
    let blockLines = [];

    const flush = () => {
      if (currentRid !== null && currentClass !== null) {
        blocks.push(Convertor.sectionToJson(currentRid, currentClass, blockLines));
      }
    };

    for (const line of lines) {
      const ridMatch = line.match(/^\s*-\s*rid:\s*(\S+)/);
      if (ridMatch) {
        flush();
        currentRid = ridMatch[1];
        currentClass = null;
        blockLines = [];
        continue;
      }

      if (currentRid !== null) {
        if (currentClass === null) {
          const classMatch = line.match(/^\s*type:\s*\{[^}]*\bclass:\s*([^,}]+)/);
          if (classMatch) {
            currentClass = classMatch[1].trim();
            continue;
          }
        }
        blockLines.push(line);
      }
    }

    flush();
    return blocks;
  }

  static readValueField(field) {
    if (field == null) return '';
    if (typeof field !== 'object') return String(field).trim();

    const hasVal = field.hasValue;
    if (String(hasVal ?? '').trim() === '0') return '';

    return String(field.value ?? '').trim();
  }

  static extractCondition(data) {
    return Convertor.readValueField(data.ConditionalExpression);
  }

  static extractExpression(data) {
    return Convertor.readValueField(data.Expression);
  }

  static formatPathParts(path1, path2) {
    if (path1 && path2) return `${path1}.${path2}`;
    if (!path1 && path2) return `.${path2}`;
    if (path1 && !path2) return path1;
    return '';
  }

  static extractNameValuePath(containerObj) {
    if (!containerObj || typeof containerObj !== 'object') return '';

    const path1 = Convertor.readValueField(containerObj.name);

    let path2 = '';
    if (Array.isArray(containerObj.value)) {
      for (const candidate of containerObj.value) {
        const v = Convertor.readValueField(candidate);
        if (v) {
          path2 = v;
          break;
        }
      }
    } else {
      path2 = Convertor.readValueField(containerObj.value);
    }

    return Convertor.formatPathParts(path1, path2);
  }

  static extractPathField(pathField) {
    if (!pathField || typeof pathField !== 'object') return '';
    if (String(pathField.hasValue ?? '').trim() === '0') return '';

    const pathVal = pathField.value;
    if (!pathVal || typeof pathVal !== 'object') return '';

    return Convertor.extractNameValuePath(pathVal);
  }

  static extractGotoPath(data) {
    return Convertor.extractPathField(data.Path);
  }

  static extractScenePath(data) {
    const target = data.AppearanceAndTransition;
    if (!target || typeof target !== 'object') return '';
    if (String(target.hasValue ?? '').trim() === '0') return '';

    const holder = (target.value && typeof target.value === 'object' && !Array.isArray(target.value))
      ? target.value
      : target;

    return Convertor.extractNameValuePath(holder);
  }

  static formatJump(entry, keyword) {
    const cond = Convertor.extractCondition(entry.data);
    const path = Convertor.extractGotoPath(entry.data);
    if (cond && path) return Convertor.escapeHtml(`if ${cond} then ${keyword} ${path}`);
    if (cond) return Convertor.escapeHtml(`if ${cond}`);
    if (path) return Convertor.escapeHtml(`${keyword} ${path}`);
    return '';
  }

  static async fromFile(file, extractorsMap = {}) {
    const text = await file.text();
    const jsonBlocks = Convertor.parseAssetToJsonBlocks(text);
    return new Convertor(jsonBlocks, extractorsMap);
  }

  attachClickListener(container) {
    if (!container) return;

    container.addEventListener('click', (e) => {
      const link = e.target.closest('a.rid-link');
      if (link) {
        e.preventDefault();
        e.stopPropagation();

        const targetId = link.dataset.target;
        if (!targetId) return;

        const selector = `tr.entry-row#${CSS.escape(targetId)}`;
        const targetEl = container.querySelector(selector) || document.getElementById(targetId);
        if (!targetEl) return;

        container.querySelectorAll('tr.entry-row.highlight').forEach(el => el.classList.remove('highlight'));
        targetEl.classList.add('highlight');
        targetEl.scrollIntoView({ behavior: 'smooth', block: 'center' });
        return;
      }

      const ridCell = e.target.closest('tr.entry-row > td.col-rid');
      if (ridCell) {
        const rowEl = ridCell.closest('tr.entry-row');
        const backTargetId = rowEl?.dataset.backTarget;
        if (backTargetId) {
          e.preventDefault();
          e.stopPropagation();

          const selector = `tr.entry-row#${CSS.escape(backTargetId)}`;
          const backEl = container.querySelector(selector) || document.getElementById(backTargetId);
          if (!backEl) return;

          container.querySelectorAll('tr.entry-row.highlight').forEach(el => el.classList.remove('highlight'));
          backEl.classList.add('highlight');
          backEl.scrollIntoView({ behavior: 'smooth', block: 'center' });
          return;
        }
      }

      if (e.target.closest('tr.json-row')) return;

      const rowEl = e.target.closest('tr.entry-row');
      if (!rowEl) return;

      const jsonRow = rowEl.nextElementSibling;
      if (jsonRow && jsonRow.classList.contains('json-row')) {
        jsonRow.classList.toggle('open');
      }
    });
  }

  run() {
    let currentLabel = '';
    let currentLabelBlock = null;
    let indentDepth = 0;
    let inLabelScope = false;
    const blockByRid = new Map();
    const collapsibleClasses = new Set(['Command', 'GenericText', 'Comment', 'Empty']);

    // Initialize clean meta on every block and index by RID
    for (const block of this.jsonBlocks) {
      block.meta = {};
      const rid = String(block.rid ?? '').trim();
      if (rid && !blockByRid.has(rid)) {
        blockByRid.set(rid, block);
      }
    }

    // Pass 1: track Labels, collapse consecutive Command / GenericText / Comment / Empty runs
    // onto the preceding Label, and map target RIDs + range anchors
    let i = 0;
    while (i < this.jsonBlocks.length) {
      const block = this.jsonBlocks[i];

      if (block.class === 'Label') {
        const text = String(block.data?.labelText ?? '').trim();
        currentLabel = text || '(unnamed)';
        currentLabelBlock = block;
        currentLabelBlock.meta.labelText = currentLabel;
        if (!Array.isArray(currentLabelBlock.meta.commandRanges)) {
          currentLabelBlock.meta.commandRanges = [];
        }
        i += 1;
        continue;
      }

      if (collapsibleClasses.has(block.class)) {
        const runIds = [];
        const backTargetId = currentLabelBlock ? `rid-${currentLabelBlock.rid}` : `rid-${block.rid}`;

        while (i < this.jsonBlocks.length && collapsibleClasses.has(this.jsonBlocks[i].class)) {
          const curBlock = this.jsonBlocks[i];

          if (curBlock.class === 'Command') {
            const targetId = curBlock.data?.command && typeof curBlock.data.command === 'object'
              ? String(curBlock.data.command.id ?? '').trim()
              : '';

            if (targetId) {
              runIds.push(targetId);
              const targetBlock = blockByRid.get(targetId);
              if (targetBlock) {
                if (currentLabel && !targetBlock.meta.label) {
                  targetBlock.meta.label = currentLabel;
                }
                if (!targetBlock.meta.backTarget) {
                  targetBlock.meta.backTarget = backTargetId;
                }
              }
            }
          }

          if (currentLabelBlock) {
            curBlock.meta.collapsed = true;
          }
          i += 1;
        }

        if (currentLabelBlock) {
          const anchorInfo = {
            rid: currentLabelBlock.rid,
            label: currentLabel,
            sourceBlock: currentLabelBlock
          };

          if (runIds.length) {
            const startRid = runIds[0];
            const endRid = runIds[runIds.length - 1];

            currentLabelBlock.meta.commandRanges.push({
              start: startRid,
              end: endRid,
              label: currentLabel,
              labelRid: currentLabelBlock.rid
            });

            const firstTargetBlock = blockByRid.get(startRid);
            if (firstTargetBlock && !firstTargetBlock.meta.rangeAnchor) {
              firstTargetBlock.meta.rangeAnchor = anchorInfo;
            }
          } else {
            // No Command IDs in this collapsed run (e.g. GenericText / Comment / Empty):
            // anchor before the next non-collapsible block if one exists
            let nextIdx = i;
            while (
              nextIdx < this.jsonBlocks.length &&
              (this.jsonBlocks[nextIdx].meta.collapsed || this.jsonBlocks[nextIdx].class === 'Label')
            ) {
              nextIdx += 1;
            }
            const nextBlock = this.jsonBlocks[nextIdx];
            if (nextBlock && !nextBlock.meta.rangeAnchor) {
              nextBlock.meta.rangeAnchor = anchorInfo;
            }
          }
        }
        continue;
      }

      i += 1;
    }

    // Pass 2: compute indentation metadata and render non-collapsed rows from block.meta
    const rows = [];

    for (const block of this.jsonBlocks) {
      const cls = block.class;

      if (block.meta.label || block.meta.rangeAnchor) {
        inLabelScope = true;
      }

      if (cls === 'Return') {
        inLabelScope = false;
      }

      if (cls === 'EndIf' || cls === 'ElseIf' || cls === 'Else') {
        indentDepth = Math.max(0, indentDepth - 1);
      }

      block.meta.indentDepth = indentDepth;
      block.meta.labelIndented = inLabelScope;

      if (cls === 'BeginIf' || cls === 'ElseIf' || cls === 'Else') {
        indentDepth += 1;
      }

      if (block.meta.collapsed) {
        continue;
      }

      const hasHandler = Object.prototype.hasOwnProperty.call(this.extractors, cls);
      const handler = hasHandler ? this.extractors[cls] : null;

      let extractorsResponse = '';
      if (typeof handler === 'function') {
        extractorsResponse = handler(block);
      } else if (handler && typeof handler.extract === 'function') {
        extractorsResponse = handler.extract(block);
      } else if (!hasHandler) {
        extractorsResponse = Convertor.escapeHtml(cls);
      }

      const assignedLabel = block.meta.label || '';
      const backTargetRid = block.meta.backTarget || '';
      const targetIndentSpaces = block.meta.labelIndented ? '  ' : '';
      const lineIndentDepth = block.meta.indentDepth || 0;

      const escapedRid = Convertor.escapeHtml(block.rid);
      const escapedBackTarget = Convertor.escapeHtml(backTargetRid);

      const rangeParts = Array.isArray(block.meta.commandRanges)
        ? block.meta.commandRanges.map(({ start, end }) => (
            start === end
              ? `[${Convertor.linkRid(start)}]`
              : `[${Convertor.linkRid(start)} - ${Convertor.linkRid(end)}]`
          ))
        : [];
      const rangeSuffix = rangeParts.length
        ? ` <span class="text-[#94a3b8]">${rangeParts.join(' ')}</span>`
        : '';

      const spaces = `${targetIndentSpaces}${'  '.repeat(lineIndentDepth)}`;
      const baseContent = `${extractorsResponse || ''}${rangeSuffix}`;
      const responseHtml = baseContent
        ? `${spaces}${baseContent.replace(/\n/g, `\n${spaces}`)}`
        : '';

      const backAttr = backTargetRid ? ` data-back-target="${escapedBackTarget}"` : '';

      if (block.meta.rangeAnchor) {
        const anchorRid = String(block.meta.rangeAnchor.rid ?? '').trim();
        const anchorLabel = String(block.meta.rangeAnchor.label ?? '').trim();
        const escapedAnchorRid = Convertor.escapeHtml(anchorRid);
        const anchorHtml = `<span class="text-[#38bdf8] font-semibold">Class</span> <span class="text-[#f5d0fe] font-semibold">${Convertor.escapeHtml(anchorLabel)}</span>`;
        const anchorJson = Convertor.escapeHtml(
          JSON.stringify(block.meta.rangeAnchor.sourceBlock ?? {}, null, 2)
        );

        rows.push({
          rid: anchorRid,
          label: anchorLabel,
          backTarget: '',
          meta: block.meta.rangeAnchor.sourceBlock?.meta || {},
          json: block.meta.rangeAnchor.sourceBlock || null,
          response: `Class ${anchorLabel}`,
          html: `
            <tr class="entry-row" id="rid-${escapedAnchorRid}">
              <td class="col-rid">${escapedAnchorRid}</td>
              <td class="col-res">${anchorHtml}</td>
            </tr>
            <tr class="json-row">
              <td class="json-cell" colspan="2">
                <pre class="json-panel">${anchorJson}</pre>
              </td>
            </tr>
          `
        });
      }

      rows.push({
        rid: block.rid,
        label: assignedLabel,
        backTarget: backTargetRid,
        meta: block.meta,
        json: block,
        response: extractorsResponse,
        html: `
          <tr class="entry-row" id="rid-${escapedRid}"${backAttr}>
            <td class="col-rid">${escapedRid}</td>
            <td class="col-res">${responseHtml}</td>
          </tr>
          <tr class="json-row">
            <td class="json-cell" colspan="2">
              <pre class="json-panel">${Convertor.escapeHtml(JSON.stringify(block, null, 2))}</pre>
            </td>
          </tr>
        `
      });
    }

    return rows;
  }
}