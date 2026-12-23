const UNITY_TAG_IDS = [
  1, 4, 20, 23, 33, 43, 48, 54, 64, 65, 81, 82, 102, 108, 114, 115,
  120, 124, 132, 135, 136, 137, 143, 144, 145, 146, 147, 148, 150,
  184, 198, 199, 212, 213, 222, 223, 224, 225, 226, 241, 258
];
class ScriptLoader {
  static async _load(scriptName) {
    const [assetName, targetLabel] = scriptName.split('.');
    return [assetName, targetLabel, await ScriptLoader._loadFromUrl(`${BasePath}${assetName}.asset`)];
  }

  static async _loadFromUrl(url) {
    const res = await fetch(url);
    if (!res.ok) {
      throw new Error(`Failed to load url "${url}" (${res.status})`);
    }
    const rawList = (await parseUnityYamlText(await res.text()))[0].MonoBehaviour.references.RefIds;
    const result = [];
    for (const rid of rawList) {
      const newRid = new Rid(rid, rawList);
      if (!newRid.meta.isScriptLine) break;
      result.push(newRid);
    }
    return result;
  }
  static async loadFromFile(file) {
    const rawList = (await parseUnityYamlText(await file.text()))?.[0]?.MonoBehaviour?.references?.RefIds ?? [];
    const result = [];
    for (const rid of rawList) {
      const newRid = new Rid(rid, rawList);
      if (!newRid.meta.isScriptLine) break;
      result.push(newRid);
    }
    return result;
  }
}
function createUnitySchema(extraIds = []) {
  const ids = [...new Set([...UNITY_TAG_IDS, ...extraIds])];
  const unityTypes = ids.map(
    (id) =>
      new jsyaml.Type(`tag:unity3d.com,2011:${id}`, {
        kind: "mapping",
        construct(data) {
          return data;
        },
      })
  );
  return jsyaml.DEFAULT_SCHEMA.extend(unityTypes);
}

function parseUnityYamlText(text, extraIds = []) {
  const anchors = [];
  const docRegex = /^---\s+!u!(\d+)\s+&(\d+)/gm;
  let match;
  while ((match = docRegex.exec(text)) !== null) {
    anchors.push({ classId: Number(match[1]), fileId: match[2] });
  }

  let schema = createUnitySchema(extraIds);

  while (true) {
    try {
      const docs = [];
      jsyaml.loadAll(
        text,
        (doc, idx) => {
          const meta = anchors[idx] || {};
          docs.push({
            _classId: meta.classId ?? null,
            _fileId: meta.fileId ?? null,
            ...doc,
          });
        },
        { schema }
      );
      return docs;
    } catch (err) {
      const tagMatch =
        err && typeof err.reason === "string"
          ? err.reason.match(/^unknown tag !<([^>]+)>/)
          : null;
      if (!tagMatch) throw err;

      const extraType = new jsyaml.Type(tagMatch[1], {
        kind: "mapping",
        construct(data) {
          return data;
        },
      });
      schema = schema.extend([extraType]);
    }
  }
}

class UILoader {
  static async loadFromUrl(url, { basePath = typeof BasePath !== 'undefined' ? BasePath : '', extraIds = [] } = {}) {
    const resolvedUrl = url.includes('://') || url.startsWith('/') ? url : `${basePath}${url}`;
    const res = await fetch(resolvedUrl);
    if (!res.ok) {
      throw new Error(`Failed to load prefab "${resolvedUrl}" (${res.status})`);
    }
    return UILoader.parsePrefabText(await res.text(), { extraIds });
  }

  static async loadFromFile(file, { extraIds = [] } = {}) {
    return UILoader.parsePrefabText(await file.text(), { extraIds });
  }

  static parsePrefabText(yamlText, { extraIds = [] } = {}) {
    const docs = parseUnityYamlText(yamlText, extraIds);
    const byFileId = new Map();
    const gameObjects = new Map();
    const components = [];
    const transformsById = new Map();

    for (const doc of docs) {
      const fileId = doc?._fileId != null ? String(doc._fileId) : null;
      if (fileId) byFileId.set(fileId, doc);

      const kind = Object.keys(doc || {}).find((k) => !k.startsWith('_'));
      if (!kind) continue;

      const data = doc[kind];
      const entry = { fileId, classId: doc._classId ?? null, kind, data };
      components.push(entry);

      if (kind === 'GameObject') {
        gameObjects.set(fileId, {
          fileId,
          name: data?.m_Name ?? '',
          isActive: Boolean(data?.m_IsActive),
          layer: data?.m_Layer ?? 0,
          tag: data?.m_TagString ?? 'Untagged',
          parentGameObjectId: null,
          rectTransform: null,
          components: [],
          children: [],
          path: '',
        });
      } else if (kind === 'RectTransform' || kind === 'Transform') {
        transformsById.set(fileId, entry);
      }
    }

    for (const comp of components) {
      const goId = comp.data?.m_GameObject?.fileID;
      if (goId == null) continue;
      const go = gameObjects.get(String(goId));
      if (!go) continue;
      go.components.push(comp);
      if (comp.kind === 'RectTransform') go.rectTransform = comp.data;
    }

    const roots = [];
    for (const go of gameObjects.values()) {
      const tComp = go.components.find((c) => c.kind === 'RectTransform' || c.kind === 'Transform');
      const fatherId = tComp?.data?.m_Father?.fileID;
      const parentTransform = fatherId ? transformsById.get(String(fatherId)) : null;
      const parentGoId = parentTransform?.data?.m_GameObject?.fileID;
      const parentGo = parentGoId ? gameObjects.get(String(parentGoId)) : null;

      if (parentGo) {
        go.parentGameObjectId = parentGo.fileId;
        parentGo.children.push(go);
      } else {
        roots.push(go);
      }
    }

    const assignPaths = (node, prefix = '') => {
      node.path = prefix ? `${prefix}/${node.name}` : node.name;
      for (const child of node.children) assignPaths(child, node.path);
    };
    for (const root of roots) assignPaths(root);

    return {
      docs,
      byFileId,
      components,
      gameObjects: [...gameObjects.values()],
      roots,
    };
  }

  static toJSON(prefabData, { space = 2 } = {}) {
    return JSON.stringify(
      {
        gameObjects: prefabData.gameObjects,
        roots: prefabData.roots,
        components: prefabData.components,
      },
      null,
      space
    );
  }
}

class Rid {
  constructor(obj, rawList) {
    Object.assign(this, obj);
    this.meta = {
      className: this.type.class,
      isScriptLine: [
        'LabelScriptLine',
        'CommentScriptLine',
        'CommandScriptLine',
        'GenericTextScriptLine',
        'EmptyScriptLine',
      ].includes(this.type.class)
    };
    
    if (this.data.command?.id) {
      this.meta.ref = new Rid(rawList[this.data.command.id]);
    }
    if (Array.isArray(this.data.inlinedCommands)) {
      this.meta.refs = this.data.inlinedCommands.map((cmd) => new Rid(rawList?.[cmd?.id])).filter(Boolean);
    }

    if (!this.meta.isScriptLine) {
      this.meta = {
          ...this.meta,
          AuthorId: this._getValue('AuthorId'),
          Text: this._getValue('Text'),
          Path: this._getPath('Path'),
          GotoPath: this._getPath('GotoPath'),
          GosubPath: this._getPath('GosubPath'),
          Background: this._getPath('AppearanceAndTransition'),
          OnSelected: this._getArray('OnSelected'),
          Conditional: this._getValue('ConditionalExpression'),
          Expression: this._getValue('Expression'),
          ChoiceSummary: this._getValue('ChoiceSummary'),
          BgmPath: this._getValue('BgmPath'),
          IdAndAppearance: this._getPath('IdAndAppearance'),
          ScenePosition: this._getPossition('ScenePosition'),
          Transition: this._getValue('Transition'),
          Duration: this._getValue('Duration'),
          WaitMode: this._getValue('WaitMode')
      };
    }
    this.type = JSON.stringify(this.type);
  }

  _getPossition(attribute) {
    if (!this.data?.[attribute]) return '';
    return this.data[attribute].value.map((v) => v.value);
  }

  _getArray(attribute) {
    if (!this.data?.[attribute]) return [];
    const staticVal = []
    for (const v of this.data[attribute]?.value || []) {
      if (v.value != '') staticVal.push(v.value);
    }
    return staticVal;
  }
  
  _getValue(attribute) {
    if (!this.data?.[attribute]) return '';
    const staticVal = this.data[attribute]?.value ?? '';
    const dynamicVal = this.data[attribute]?.dynamicValue?.ValueText ?? '';
    return staticVal || dynamicVal;
  }
  
  _getPath(attribute) {
      const entry = this.data?.[attribute];
      if (!entry) return '';

      const dynamic = entry.dynamicValue?.ValueText ?? '';
      if (dynamic) return dynamic;

      const path1 = entry.value?.name?.value ?? '';
      const path2 = entry.value?.value?.value ?? '';
      if (!path1 && !path2) return '';

      const prefix = path1 || this.data.playbackSpot?.scriptName || '';
      return [prefix, path2].filter(Boolean).join('.');
    }

  log() {
    if (this.meta.isLabel) return;
    let logs = [this.rid, this.data?.playbackSpot?.scriptName, this.meta.className];
    switch (this.meta.className) {
      case 'SetCustomVariable':
        logs.push(`if ${this.meta.Conditional || 'true'} then ${this.meta.Expression}`);
        break;
      case 'ModifyBackground':
        logs.push(`${this.meta.Background}`);
        break;
      case 'AddChoice':
        logs.push(`if ${this.meta.Conditional || 'true'} then ${this.meta.ChoiceSummary} then ${this.meta.OnSelected} ${this.meta.GotoPath} ${this.meta.GosubPath}`);
        break;
    }
    logs.push(this);
    console.log(...logs);
  }
}

class Helper {
  static SetBackground(Background) {
    if (!Background) return;
    const vars = CustomVars.loadAll();
    const bg = String(Background)
      .replace(/\{(\w+)\}/g, (_, k) => vars[k] ?? '')
      .split('.')[0];
    if (!bg) return;
    console.log(bg);
    document.body.style.backgroundImage = `url("/tomieWGM_Data/Resources/Backgrounds/MainBackground/${bg}.jpg")`;
    document.body.style.backgroundSize = 'cover';
    document.body.style.backgroundPosition = 'center';
    document.body.style.backgroundRepeat = 'no-repeat';
  }

  static async Stop() {
    console.log('SkipInput USE: waiting for mouse click');
    return new Promise((resolve) => {
      const onClick = (e) => {
        if (e.target.closest('button, a, input, select, textarea, #title-ui-layer, #new-game-overlay, #vars-panel, #choices-panel')) return;
        document.removeEventListener('click', onClick);
        resolve();
      };
      document.addEventListener('click', onClick);
    });
  }

  static Print(Text) {
    tipTextEl.insertAdjacentHTML('beforeend', String(Text ?? '')
      .replace(/<color=([^>]+)>/gi, '<span style="color:$1">')
      .replace(/<\/color>/gi, '</span>'));
    tipPanelEl.classList.remove('hidden');
  }

  static LineBreak() {
    tipPanelEl.classList.remove('hidden');
    tipTextEl.insertAdjacentHTML('beforeend', '<br>');
  }

  static HidePrinter() {
    tipTextEl.innerHTML = '';
    tipPanelEl.classList.add('hidden');
  }
}
