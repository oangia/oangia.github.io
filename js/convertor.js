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

    const labelIndicator = container.querySelector('#activeLabelBanner');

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

        const activeLabel = targetEl.dataset.label || '(no label)';
        if (labelIndicator) {
          labelIndicator.textContent = `Label: ${activeLabel}`;
          labelIndicator.classList.remove('hidden');
        }

        targetEl.scrollIntoView({ behavior: 'smooth', block: 'center' });
        return;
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

    return this.jsonBlocks.map((block) => {
      if (block.class === 'Label') {
        const text = String(block.data?.labelText ?? '').trim();
        currentLabel = text || '(unnamed)';
      }

      const hasHandler = Object.prototype.hasOwnProperty.call(this.extractors, block.class);
      const handler = hasHandler ? this.extractors[block.class] : null;

      let extractorsResponse = '';
      if (typeof handler === 'function') {
        extractorsResponse = handler(block);
      } else if (handler && typeof handler.extract === 'function') {
        extractorsResponse = handler.extract(block);
      } else if (!hasHandler) {
        extractorsResponse = Convertor.escapeHtml(block.class);
      }

      const escapedRid = Convertor.escapeHtml(block.rid);
      const escapedLabel = Convertor.escapeHtml(currentLabel);
      const responseHtml = extractorsResponse || '';

      return {
        rid: block.rid,
        label: currentLabel,
        json: block,
        response: extractorsResponse,
        html: `
          <tr class="entry-row" id="rid-${escapedRid}" data-label="${escapedLabel}">
            <td class="col-rid">${escapedRid}</td>
            <td class="col-res">${responseHtml}</td>
          </tr>
          <tr class="json-row">
            <td class="json-cell" colspan="2">
              <pre class="json-panel">${Convertor.escapeHtml(JSON.stringify(block, null, 2))}</pre>
            </td>
          </tr>
        `
      };
    });
  }
}
