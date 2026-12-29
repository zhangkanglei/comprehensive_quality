(function(vue) {
  "use strict";
  function currentPageCaptureScreenshot(fullPage, callback) {
    var _a;
    const pages = getCurrentPages();
    const currentPage = pages[pages.length - 1];
    (_a = currentPage.vm) === null || _a === void 0 ? void 0 : _a.$viewToTempFilePath({
      wholeContent: fullPage,
      overwrite: true,
      success: (res) => {
        const fileManager = uni.getFileSystemManager();
        fileManager.readFile({
          encoding: "base64",
          filePath: res.tempFilePath,
          success(readFileRes) {
            callback(readFileRes.data, "");
          },
          fail(err) {
            callback("", `captureScreenshot fail: ${JSON.stringify(err)}`);
          }
        });
      },
      fail: (err) => {
        callback("", `captureScreenshot fail: ${JSON.stringify(err)}`);
      }
    });
  }
  function initRuntimeSocket(hosts, port, id) {
    if (hosts == "" || port == "" || id == "")
      return Promise.resolve(null);
    return hosts.split(",").reduce((promise, host) => {
      return promise.then((socket) => {
        if (socket != null)
          return Promise.resolve(socket);
        return tryConnectSocket(host, port, id);
      });
    }, Promise.resolve(null));
  }
  const SOCKET_TIMEOUT = 500;
  function tryConnectSocket(host, port, id) {
    return new Promise((resolve, reject) => {
      const socket = uni.connectSocket({
        url: `ws://${host}:${port}/${id}`,
        fail() {
          resolve(null);
        }
      });
      const timer = setTimeout(() => {
        socket.close({
          code: 1006,
          reason: "connect timeout"
        });
        resolve(null);
      }, SOCKET_TIMEOUT);
      socket.onOpen((e) => {
        clearTimeout(timer);
        resolve(socket);
      });
      socket.onClose((e) => {
        clearTimeout(timer);
        resolve(null);
      });
      socket.onError((e) => {
        clearTimeout(timer);
        resolve(null);
      });
      socket.onMessage((result) => {
        if (typeof result["data"] == "string") {
          const message = JSON.parse(result["data"]);
          if (message["type"] == "screencap") {
            const id2 = message["id"];
            currentPageCaptureScreenshot(message["fullPage"], (base64, error) => {
              socket.send({
                data: JSON.stringify({
                  id: id2,
                  base64,
                  error
                })
              });
            });
          }
        }
        resolve(null);
      });
    });
  }
  function initRuntimeSocketService() {
    const hosts = "192.168.31.203";
    const port = "8090";
    const id = "app-android_B44Pda";
    return Promise.resolve().then(() => {
      return initRuntimeSocket(hosts, port, id).then((socket) => {
        if (socket == null) {
          return false;
        }
        return true;
      });
    }).catch(() => {
      return false;
    });
  }
  initRuntimeSocketService();
  const BASE_URL = "http://192.168.31.203:8000";
  const TOKEN_KEY = "cq_token";
  const USER_KEY = "cq_user";
  const CRED_KEY = "cq_cred";
  let memoryToken = "";
  function getToken() {
    if (memoryToken.length > 0) {
      return memoryToken;
    }
    const saved = uni.getStorageSync(TOKEN_KEY, true);
    memoryToken = saved == null ? "" : saved;
    return memoryToken;
  }
  function setToken(token) {
    memoryToken = token;
    uni.setStorageSync(TOKEN_KEY, token);
  }
  function clearToken() {
    memoryToken = "";
    uni.removeStorageSync(TOKEN_KEY);
    uni.removeStorageSync(USER_KEY);
  }
  function saveCredential(username, password) {
    uni.setStorageSync(CRED_KEY, UTS.JSON.stringify(new UTSJSONObject({ u: username, p: password })));
  }
  function getCredential() {
    const raw = uni.getStorageSync(CRED_KEY, true);
    if (raw == null || raw.length == 0) {
      return null;
    }
    try {
      return UTS.JSON.parse(raw);
    } catch (e) {
      return null;
    }
  }
  function clearCredential() {
    uni.removeStorageSync(CRED_KEY);
  }
  function saveUser(user = null) {
    uni.setStorageSync(USER_KEY, UTS.JSON.stringify(user));
  }
  function getUser() {
    const raw = uni.getStorageSync(USER_KEY, true);
    if (raw == null || raw.length == 0) {
      return null;
    }
    try {
      return UTS.JSON.parse(raw);
    } catch (e) {
      return null;
    }
  }
  function mediaUrl(path) {
    if (path == null || path.length == 0) {
      return "";
    }
    if (path.indexOf("http") == 0) {
      return path;
    }
    const token = getToken();
    const sep = path.indexOf("?") >= 0 ? "&" : "?";
    return BASE_URL + path + sep + "token=" + token;
  }
  function request(path, method, data = null) {
    return new Promise((resolve, reject) => {
      const header = new UTSJSONObject({ "Content-Type": "application/json" });
      const token = getToken();
      if (token.length > 0) {
        header["Authorization"] = "Bearer " + token;
      }
      uni.request({
        url: BASE_URL + path,
        method,
        data,
        header,
        success: (res) => {
          const body = res.data;
          if (body != null && body.ok == true) {
            resolve(body.data);
          } else {
            const msg = body != null && body.message != null ? body.message : "请求失败（" + res.statusCode + "）";
            if (res.statusCode == 401) {
              clearToken();
            }
            reject(new UTSJSONObject({ message: msg, statusCode: res.statusCode }));
          }
        },
        fail: (err) => {
          reject(new UTSJSONObject({ message: "网络连接失败，请检查网络后重试", statusCode: 0 }));
        },
        isUTS: true
      });
    });
  }
  function get(path, data = null) {
    return request(path, "GET", data);
  }
  function post(path, data = null) {
    return request(path, "POST", data);
  }
  function uploadPhoto(filePath) {
    return new Promise((resolve, reject) => {
      const token = getToken();
      uni.uploadFile({
        url: BASE_URL + "/api/v1/uploads/photo",
        filePath,
        name: "file",
        header: new UTSJSONObject({ "Authorization": "Bearer " + token }),
        success: (res) => {
          try {
            const body = UTS.JSON.parse(res.data);
            if (body.ok == true) {
              resolve(body.data);
            } else {
              reject(new UTSJSONObject({ message: body.message }));
            }
          } catch (e) {
            reject(new UTSJSONObject({ message: "照片上传失败" }));
          }
        },
        fail: (err) => {
          reject(new UTSJSONObject({ message: "照片上传失败，请重试" }));
        }
      });
    });
  }
  const _style_0$4 = {};
  const _export_sfc = (sfc, props) => {
    const target = sfc.__vccOpts || sfc;
    for (const [key, val] of props) {
      target[key] = val;
    }
    return target;
  };
  const __className$3 = "GenPagesLoginLogin";
  const _sfc_main$4 = /* @__PURE__ */ vue.defineVaporSharedDataComponent({
    __dynamicSharedData: true,
    __hash: "00caaa30",
    __className: __className$3,
    __filename: "pages/login/login.uvue",
    __name: "login",
    setup(__props) {
      const __sharedDataRenderer = vue.useSharedDataRenderer();
      const __sharedData = __sharedDataRenderer == "component" ? vue.withSharedDataComponent(new UniDynamicSharedDataComponent(vue.useSharedDataScope(), vue.useSharedDataComponentOptions({ bundleKey: "GenPagesLoginLoginSharedData", sharedDataClassId: 0 }))) : vue.withSharedDataPage(new UniDynamicSharedDataPage(vue.useSharedDataPageId(), vue.useSharedDataPageOptions({ bundleKey: "GenPagesLoginLoginSharedData", sharedDataClassId: 0 })));
      vue.useSharedDataScope(__sharedData);
      const username = vue.ref("");
      const password = vue.ref("");
      const loading = vue.ref(false);
      const errMsg = vue.ref("");
      function goHome() {
        uni.switchTab({ url: "/pages/evaluate/evaluate" });
      }
      function doLogin() {
        if (loading.value) {
          return;
        }
        const u = username.value.trim();
        const p = password.value;
        if (u.length == 0) {
          errMsg.value = "请输入账号";
          return;
        }
        if (p.length == 0) {
          errMsg.value = "请输入密码";
          return;
        }
        errMsg.value = "";
        loading.value = true;
        post("/api/v1/auth/login", { username: u, password: p }).then((data) => {
          setToken(data.token);
          saveUser(data.user);
          saveCredential(u, p);
          loading.value = false;
          if (data.user.must_change_password == true) {
            uni.showModal({
              title: "请先修改密码",
              content: "当前使用的是初始密码，为账号安全请尽快在「我的」中修改。",
              showCancel: false,
              success: (_) => {
                goHome();
              }
            });
          } else {
            goHome();
          }
        }).catch((err) => {
          loading.value = false;
          errMsg.value = err.message;
          if (err.statusCode == 401) {
            clearCredential();
          }
        });
      }
      const cached = getUser();
      if (cached != null) {
        username.value = cached.username == null ? "" : cached.username;
      }
      const savedCred = getCredential();
      if (savedCred != null) {
        const su = savedCred.u == null ? "" : savedCred.u;
        const sp = savedCred.p == null ? "" : savedCred.p;
        if (su.length > 0 && sp.length > 0) {
          username.value = su;
          password.value = sp;
          if (getToken().length == 0) {
            doLogin();
          }
        }
      }
      return () => {
        "raw js";
        const _component_input = vue.resolveComponent("input");
        const _on_update_value = (_value) => username.value = _value;
        const n6 = vue.createSharedDataComponentWithFallback(_component_input, "206293ca", {
          class: "input",
          value: () => username.value,
          "onUpdate:value": () => _on_update_value,
          placeholder: "请输入账号",
          disabled: () => loading.value
        });
        vue.setSharedData(__sharedData, 2, n6?.sharedData ?? null);
        const _on_update_value1 = (_value) => password.value = _value;
        const n9 = vue.createSharedDataComponentWithFallback(_component_input, "20629b05", {
          class: "input",
          value: () => password.value,
          "onUpdate:value": () => _on_update_value1,
          password: "",
          placeholder: "请输入密码",
          disabled: () => loading.value
        });
        vue.setSharedData(__sharedData, 3, n9?.sharedData ?? null);
        vue.createSharedDataIf(() => vue.setSharedData(__sharedData, 0, vue.toSharedDataBoolean(errMsg.value.length > 0)), () => {
          vue.renderSharedDataEffect(() => vue.setSharedData(__sharedData, 1, vue.toDisplayString(errMsg.value)));
        });
        vue.setSharedDataEvent(__sharedData, 4, doLogin);
        vue.setSharedDataAttr(__sharedData, 5, vue.toSharedDataAttrBoolean(false, true));
        vue.renderSharedDataEffect(() => vue.setSharedData(__sharedData, 6, vue.toDisplayString(loading.value ? "登录中…" : "登 录")));
        return __sharedData;
      };
    }
  });
  const PagesLoginLogin = /* @__PURE__ */ _export_sfc(_sfc_main$4, [["styles", [_style_0$4]], ["__scriptLang", "ts"]]);
  const _style_0$3 = {};
  const __className$2 = "GenPagesEvaluateEvaluate";
  const _sfc_main$3 = /* @__PURE__ */ vue.defineVaporSharedDataComponent({
    __dynamicSharedData: true,
    __hash: "ee53a7f0",
    __className: __className$2,
    __filename: "pages/evaluate/evaluate.uvue",
    __name: "evaluate",
    setup(__props) {
      const __sharedDataRenderer = vue.useSharedDataRenderer();
      const __sharedData = __sharedDataRenderer == "component" ? vue.withSharedDataComponent(new UniDynamicSharedDataComponent(vue.useSharedDataScope(), vue.useSharedDataComponentOptions({ bundleKey: "GenPagesEvaluateEvaluateSharedData", sharedDataClassId: 0 }))) : vue.withSharedDataPage(new UniDynamicSharedDataPage(vue.useSharedDataPageId(), vue.useSharedDataPageOptions({ bundleKey: "GenPagesEvaluateEvaluateSharedData", sharedDataClassId: 0 })));
      const __sharedDataScope = vue.useSharedDataScope(__sharedData);
      const classes = vue.ref([]);
      const classIndex = vue.ref(0);
      const students = vue.ref([]);
      const tree = vue.ref([]);
      const templateName = vue.ref("");
      const selectedStudentIds = vue.ref([]);
      const selectedIndicatorIds = vue.ref([]);
      const comment = vue.ref("");
      const photos = vue.ref([]);
      const submitting = vue.ref(false);
      const loaded = vue.ref(false);
      const booted = vue.ref(false);
      const canSubmit = vue.computed(() => {
        return selectedStudentIds.value.length > 0 && selectedIndicatorIds.value.length > 0 && !submitting.value;
      });
      function isStudentOn(id) {
        return selectedStudentIds.value.indexOf(id) >= 0;
      }
      function isIndicatorOn(id) {
        return selectedIndicatorIds.value.indexOf(id) >= 0;
      }
      function toggleStudent(id) {
        const idx = selectedStudentIds.value.indexOf(id);
        if (idx >= 0) {
          selectedStudentIds.value.splice(idx, 1);
        } else {
          selectedStudentIds.value.push(id);
        }
      }
      function toggleIndicator(id) {
        const idx = selectedIndicatorIds.value.indexOf(id);
        if (idx >= 0) {
          selectedIndicatorIds.value.splice(idx, 1);
        } else {
          selectedIndicatorIds.value.push(id);
        }
      }
      function loadStudents() {
        if (classes.value.length == 0) {
          return;
        }
        const cid = classes.value[classIndex.value].id;
        get("/api/v1/classes/" + cid + "/students", {}).then((data) => {
          students.value = data;
          loaded.value = true;
        }).catch((err) => {
          uni.showToast({ title: err.message, icon: "none" });
        });
      }
      function loadIndicators() {
        if (classes.value.length == 0) {
          return;
        }
        const cid = classes.value[classIndex.value].id;
        get("/api/v1/classes/" + cid + "/indicators", {}).then((data) => {
          templateName.value = data.template == null ? "" : data.template;
          tree.value = data.tree;
        }).catch((err) => {
          uni.showToast({ title: err.message, icon: "none" });
        });
      }
      function switchClass(i) {
        if (i == classIndex.value) {
          return;
        }
        classIndex.value = i;
        selectedStudentIds.value = [];
        selectedIndicatorIds.value = [];
        loadStudents();
        loadIndicators();
      }
      function pickPhotos() {
        uni.chooseImage({
          count: 6 - photos.value.length,
          sizeType: ["compressed"],
          success: (res) => {
            const paths = res.tempFilePaths;
            for (let i = 0; i < paths.length; i++) {
              uploadOne(paths[i]);
            }
          }
        });
      }
      let uploadingCount = 0;
      function endUpload() {
        uploadingCount = uploadingCount - 1;
        if (uploadingCount <= 0) {
          uploadingCount = 0;
          uni.hideLoading();
        }
      }
      function uploadOne(localPath) {
        uploadingCount = uploadingCount + 1;
        uni.showLoading({ title: "上传中 " + uploadingCount });
        uploadPhoto(localPath).then((data) => {
          endUpload();
          photos.value.push({ path: data.path, thumb: data.thumb, url: data.url });
        }).catch((err) => {
          endUpload();
          uni.showToast({ title: err.message, icon: "none" });
        });
      }
      function removePhoto(i) {
        photos.value.splice(i, 1);
      }
      function submit() {
        if (!canSubmit.value) {
          return;
        }
        submitting.value = true;
        const paths = [];
        for (let i = 0; i < photos.value.length; i++) {
          paths.push(photos.value[i].path);
        }
        const payload = {
          class_id: classes.value[classIndex.value].id,
          student_ids: selectedStudentIds.value,
          indicator_ids: selectedIndicatorIds.value,
          comment: comment.value,
          photo_paths: paths
        };
        post("/api/v1/evaluations", payload).then((data) => {
          submitting.value = false;
          uni.showToast({ title: "已记录 " + data.created + " 名学生", icon: "success" });
          selectedStudentIds.value = [];
          selectedIndicatorIds.value = [];
          comment.value = "";
          photos.value = [];
          loadStudents();
        }).catch((err) => {
          submitting.value = false;
          uni.showToast({ title: err.message, icon: "none" });
        });
      }
      function boot() {
        if (getToken().length == 0) {
          uni.redirectTo({ url: "/pages/login/login" });
          return;
        }
        get("/api/v1/classes", {}).then((data) => {
          const list = data;
          let prevId = 0;
          if (classes.value.length > 0 && classIndex.value < classes.value.length) {
            prevId = classes.value[classIndex.value].id;
          }
          classes.value = list;
          let nextIndex = 0;
          for (let i = 0; i < list.length; i++) {
            if (list[i].id == prevId) {
              nextIndex = i;
            }
          }
          classIndex.value = nextIndex;
          if (list.length > 0) {
            loadStudents();
            loadIndicators();
          }
        }).catch((err) => {
          uni.showToast({ title: err.message, icon: "none" });
        });
      }
      vue.onShow(() => {
        if (!booted.value) {
          booted.value = true;
          boot();
          return;
        }
        loadStudents();
      });
      return () => {
        "raw js";
        const _component_textarea = vue.resolveComponent("textarea");
        vue.createSharedDataFor(vue.setSharedDataScoped(__sharedData, 0, vue.createSharedDataVFor(__sharedDataScope, () => new UniDynamicSharedData(__sharedDataScope, { bundleKey: `${__className$2}SharedData`, sharedDataClassId: 1 }))), () => classes.value, (__sharedData_VFor0, _for_item0, _for_key0) => {
          vue.setSharedDataEvent(__sharedData_VFor0, 1, () => switchClass(_for_key0.value));
          vue.renderSharedDataEffect(() => {
            const _c = _for_item0.value;
            vue.setSharedDataClass(__sharedData_VFor0, 2, ["class-chip", _for_key0.value == classIndex.value ? "class-chip-on" : ""]);
            vue.setSharedDataClass(__sharedData_VFor0, 3, ["class-chip-text", _for_key0.value == classIndex.value ? "class-chip-text-on" : ""]);
            vue.setSharedData(__sharedData_VFor0, 4, vue.toDisplayString(_c.grade));
            vue.setSharedData(__sharedData_VFor0, 5, vue.toDisplayString(_c.name));
          });
          return null;
        }, (__sharedData_VFor0, c, i) => vue.setSharedData(__sharedData_VFor0, 0, vue.toDisplayString(c.id)), 1);
        vue.renderSharedDataEffect(() => vue.setSharedData(__sharedData, 10, vue.toDisplayString(selectedStudentIds.value.length)));
        vue.createSharedDataFor(vue.setSharedDataScoped(__sharedData, 2, vue.createSharedDataVFor(__sharedDataScope, () => new UniDynamicSharedData(__sharedDataScope, { bundleKey: `${__className$2}SharedData`, sharedDataClassId: 2 }))), () => students.value, (__sharedData_VFor1, _for_item1) => {
          vue.renderSharedDataEffect(() => vue.setSharedDataClass(__sharedData_VFor1, 5, ["student-card", isStudentOn(_for_item1.value.id) ? "student-card-on" : ""]));
          vue.createSharedDataIf(() => vue.setSharedData(__sharedData_VFor1, 1, vue.toSharedDataBoolean(_for_item1.value.avatar.length > 0)), () => {
            vue.renderSharedDataEffect(() => vue.setSharedDataAttr(__sharedData_VFor1, 2, vue.toSharedDataString(vue.unref(mediaUrl)(_for_item1.value.avatar))));
          }, () => {
            vue.renderSharedDataEffect(() => vue.setSharedData(__sharedData_VFor1, 3, vue.toDisplayString(_for_item1.value.initial)));
          }, 1285);
          vue.setSharedDataEvent(__sharedData_VFor1, 4, () => toggleStudent(_for_item1.value.id));
          vue.renderSharedDataEffect(() => {
            const _s = _for_item1.value;
            vue.setSharedData(__sharedData_VFor1, 6, vue.toDisplayString(_s.name));
            vue.setSharedData(__sharedData_VFor1, 7, vue.toDisplayString(_s.flowers));
          });
          return null;
        }, (__sharedData_VFor1, s) => vue.setSharedData(__sharedData_VFor1, 0, vue.toDisplayString(s.id)), 1);
        vue.createSharedDataIf(() => vue.setSharedData(__sharedData, 1, vue.toSharedDataBoolean(students.value.length == 0 && loaded.value)), () => {
        });
        vue.renderSharedDataEffect(() => vue.setSharedData(__sharedData, 11, vue.toDisplayString(templateName.value)));
        vue.createSharedDataFor(vue.setSharedDataScoped(__sharedData, 3, vue.createSharedDataVFor(__sharedDataScope, () => new UniDynamicSharedData(__sharedDataScope, { bundleKey: `${__className$2}SharedData`, sharedDataClassId: 3 }))), () => tree.value, (__sharedData_VFor2, _for_item2) => {
          vue.renderSharedDataEffect(() => vue.setSharedData(__sharedData_VFor2, 2, vue.toDisplayString(_for_item2.value.name)));
          vue.createSharedDataFor(vue.setSharedDataScoped(__sharedData_VFor2, 1, vue.createSharedDataVFor(__sharedDataScope, () => new UniDynamicSharedData(__sharedDataScope, { bundleKey: `${__className$2}SharedData`, sharedDataClassId: 4 }))), () => _for_item2.value.children, (__sharedData_VFor3, _for_item3) => {
            vue.renderSharedDataEffect(() => vue.setSharedData(__sharedData_VFor3, 2, vue.toDisplayString(_for_item3.value.name)));
            vue.createSharedDataFor(vue.setSharedDataScoped(__sharedData_VFor3, 1, vue.createSharedDataVFor(__sharedDataScope, () => new UniDynamicSharedData(__sharedDataScope, { bundleKey: `${__className$2}SharedData`, sharedDataClassId: 5 }))), () => _for_item3.value.children, (__sharedData_VFor4, _for_item4) => {
              vue.renderSharedDataEffect(() => {
                const _isIndicatorOn = isIndicatorOn;
                const _l3 = _for_item4.value;
                vue.setSharedDataClass(__sharedData_VFor4, 4, ["chip", _isIndicatorOn(_l3.id) ? "chip-on" : "chip-" + _l3.eval_type]);
                vue.setSharedDataClass(__sharedData_VFor4, 5, ["chip-text", _isIndicatorOn(_l3.id) ? "chip-text-on" : ""]);
                vue.setSharedData(__sharedData_VFor4, 6, vue.toDisplayString(_l3.name));
              });
              vue.createSharedDataIf(() => vue.setSharedData(__sharedData_VFor4, 1, vue.toSharedDataBoolean(_for_item4.value.default_flowers > 0)), () => {
                vue.renderSharedDataEffect(() => vue.setSharedData(__sharedData_VFor4, 2, vue.toDisplayString(_for_item4.value.default_flowers)));
              });
              vue.setSharedDataEvent(__sharedData_VFor4, 3, () => toggleIndicator(_for_item4.value.id));
              return null;
            }, (__sharedData_VFor4, l3) => vue.setSharedData(__sharedData_VFor4, 0, vue.toDisplayString(l3.id)), 1);
            return null;
          }, (__sharedData_VFor3, l2) => vue.setSharedData(__sharedData_VFor3, 0, vue.toDisplayString(l2.id)));
          return null;
        }, (__sharedData_VFor2, l1) => vue.setSharedData(__sharedData_VFor2, 0, vue.toDisplayString(l1.id)));
        const _on_update_value = (_value) => comment.value = _value;
        const n49 = vue.createSharedDataComponentWithFallback(_component_textarea, "1564b17c", {
          class: "comment",
          value: () => comment.value,
          "onUpdate:value": () => _on_update_value,
          placeholder: "记录具体表现，可留空",
          maxlength: 200
        });
        vue.setSharedData(__sharedData, 4, n49?.sharedData ?? null);
        vue.renderSharedDataEffect(() => vue.setSharedData(__sharedData, 12, vue.toDisplayString(photos.value.length)));
        vue.createSharedDataFor(vue.setSharedDataScoped(__sharedData, 5, vue.createSharedDataVFor(__sharedDataScope, () => new UniDynamicSharedData(__sharedDataScope, { bundleKey: `${__className$2}SharedData`, sharedDataClassId: 6 }))), () => photos.value, (__sharedData_VFor5, _for_item5, _for_key5) => {
          vue.setSharedDataEvent(__sharedData_VFor5, 1, () => removePhoto(_for_key5.value));
          vue.renderSharedDataEffect(() => vue.setSharedDataAttr(__sharedData_VFor5, 2, vue.toSharedDataString(vue.unref(mediaUrl)(_for_item5.value.thumb))));
          return null;
        }, (__sharedData_VFor5, p, i) => vue.setSharedData(__sharedData_VFor5, 0, vue.toDisplayString(p.path)));
        vue.createSharedDataIf(() => vue.setSharedData(__sharedData, 6, vue.toSharedDataBoolean(photos.value.length < 6)), () => {
          vue.setSharedDataEvent(__sharedData, 7, pickPhotos);
        });
        vue.setSharedDataEvent(__sharedData, 8, submit);
        vue.setSharedDataAttr(__sharedData, 9, vue.toSharedDataAttrBoolean(false, true));
        vue.renderSharedDataEffect(() => {
          vue.setSharedData(__sharedData, 13, vue.toDisplayString(selectedStudentIds.value.length));
          vue.setSharedData(__sharedData, 14, vue.toDisplayString(selectedIndicatorIds.value.length));
          vue.setSharedDataClass(__sharedData, 15, ["submit-btn", canSubmit.value ? "submit-btn-on" : ""]);
          vue.setSharedData(__sharedData, 16, vue.toDisplayString(submitting.value ? "提交中…" : "提交点评"));
        });
        return __sharedData;
      };
    }
  });
  const PagesEvaluateEvaluate = /* @__PURE__ */ _export_sfc(_sfc_main$3, [["styles", [_style_0$3]], ["__scriptLang", "ts"]]);
  const _style_0$2 = {};
  const __className$1 = "GenPagesRecordsRecords";
  const _sfc_main$2 = /* @__PURE__ */ vue.defineVaporSharedDataComponent({
    __dynamicSharedData: true,
    __hash: "b47129fc",
    __className: __className$1,
    __filename: "pages/records/records.uvue",
    __name: "records",
    setup(__props) {
      const __sharedDataRenderer = vue.useSharedDataRenderer();
      const __sharedData = __sharedDataRenderer == "component" ? vue.withSharedDataComponent(new UniDynamicSharedDataComponent(vue.useSharedDataScope(), vue.useSharedDataComponentOptions({ bundleKey: "GenPagesRecordsRecordsSharedData", sharedDataClassId: 0 }))) : vue.withSharedDataPage(new UniDynamicSharedDataPage(vue.useSharedDataPageId(), vue.useSharedDataPageOptions({ bundleKey: "GenPagesRecordsRecordsSharedData", sharedDataClassId: 0 })));
      const __sharedDataScope = vue.useSharedDataScope(__sharedData);
      const items = vue.ref([]);
      const page = vue.ref(1);
      const total = vue.ref(0);
      const pages = vue.ref(1);
      const status = vue.ref(1);
      const loading = vue.ref(false);
      const loaded = vue.ref(false);
      const hasMore = vue.ref(true);
      function fetchPage(reset) {
        if (loading.value) {
          return;
        }
        if (reset) {
          page.value = 1;
          hasMore.value = true;
        } else if (!hasMore.value) {
          return;
        }
        loading.value = true;
        get("/api/v1/evaluations?status=" + status.value + "&page=" + page.value + "&size=15", {}).then((data) => {
          const list = data.items;
          if (reset) {
            items.value = list;
          } else {
            for (let i = 0; i < list.length; i++) {
              items.value.push(list[i]);
            }
          }
          total.value = data.total;
          pages.value = data.pages;
          hasMore.value = page.value < pages.value;
          page.value = page.value + 1;
          loading.value = false;
          loaded.value = true;
        }).catch((err) => {
          loading.value = false;
          uni.showToast({ title: err.message, icon: "none" });
        });
      }
      function loadMore() {
        fetchPage(false);
      }
      function setStatus(s) {
        if (s == status.value) {
          return;
        }
        status.value = s;
        items.value = [];
        loaded.value = false;
        fetchPage(true);
      }
      function revoke(id) {
        uni.showModal({
          title: "撤销点评",
          content: "撤销后该条点评的红花会一并扣回，确定撤销吗？",
          success: (res) => {
            if (res.confirm) {
              post("/api/v1/evaluations/" + id + "/revoke", {}).then((data) => {
                uni.showToast({ title: "已撤销", icon: "success" });
                fetchPage(true);
              }).catch((err) => {
                uni.showToast({ title: err.message, icon: "none" });
              });
            }
          }
        });
      }
      vue.onShow(() => {
        if (getToken().length == 0) {
          uni.redirectTo({ url: "/pages/login/login" });
          return;
        }
        fetchPage(true);
      });
      return () => {
        "raw js";
        vue.setSharedDataEvent(__sharedData, 4, () => setStatus(1));
        vue.setSharedDataEvent(__sharedData, 5, () => setStatus(2));
        vue.renderSharedDataEffect(() => {
          const _status = status.value;
          vue.setSharedDataClass(__sharedData, 8, ["filter", _status == 1 ? "filter-on" : ""]);
          vue.setSharedDataClass(__sharedData, 9, ["filter-text", _status == 1 ? "filter-text-on" : ""]);
          vue.setSharedDataClass(__sharedData, 10, ["filter", _status == 2 ? "filter-on" : ""]);
          vue.setSharedDataClass(__sharedData, 11, ["filter-text", _status == 2 ? "filter-text-on" : ""]);
          vue.setSharedData(__sharedData, 12, vue.toDisplayString(total.value));
        });
        vue.createSharedDataFor(vue.setSharedDataScoped(__sharedData, 0, vue.createSharedDataVFor(__sharedDataScope, () => new UniDynamicSharedData(__sharedDataScope, { bundleKey: `${__className$1}SharedData`, sharedDataClassId: 1 }))), () => items.value, (__sharedData_VFor0, _for_item0) => {
          vue.renderSharedDataEffect(() => {
            const _ev = _for_item0.value;
            vue.setSharedData(__sharedData_VFor0, 9, vue.toDisplayString(_ev.student));
            vue.setSharedData(__sharedData_VFor0, 10, vue.toDisplayString(_ev.grade_name));
            vue.setSharedData(__sharedData_VFor0, 11, vue.toDisplayString(_ev.class_name));
            vue.setSharedData(__sharedData_VFor0, 12, vue.toDisplayString(_ev.teacher));
            vue.setSharedData(__sharedData_VFor0, 13, vue.toDisplayString(_ev.time));
          });
          vue.createSharedDataIf(() => vue.setSharedData(__sharedData_VFor0, 7, vue.toSharedDataBoolean(_for_item0.value.status == 2)), () => {
          });
          vue.createSharedDataFor(vue.setSharedDataScoped(__sharedData_VFor0, 8, vue.createSharedDataVFor(__sharedDataScope, () => new UniDynamicSharedData(__sharedDataScope, { bundleKey: `${__className$1}SharedData`, sharedDataClassId: 2 }))), () => _for_item0.value.items, (__sharedData_VFor1, _for_item1, _for_key1) => {
            vue.renderSharedDataEffect(() => {
              const _it = _for_item1.value;
              vue.setSharedDataClass(__sharedData_VFor1, 3, ["behavior", _it.eval_type == "improve" ? "behavior-improve" : "behavior-praise"]);
              vue.setSharedData(__sharedData_VFor1, 4, vue.toDisplayString(_it.name));
            });
            vue.createSharedDataIf(() => vue.setSharedData(__sharedData_VFor1, 1, vue.toSharedDataBoolean(_for_item1.value.flowers > 0)), () => {
              vue.renderSharedDataEffect(() => vue.setSharedData(__sharedData_VFor1, 2, vue.toDisplayString(_for_item1.value.flowers)));
            });
            return null;
          }, (__sharedData_VFor1, it, i) => vue.setSharedData(__sharedData_VFor1, 0, vue.toDisplayString(i)), 1);
          vue.createSharedDataIf(() => vue.setSharedData(__sharedData_VFor0, 1, vue.toSharedDataBoolean(_for_item0.value.comment.length > 0)), () => {
            vue.renderSharedDataEffect(() => vue.setSharedData(__sharedData_VFor0, 2, vue.toDisplayString(_for_item0.value.comment)));
          });
          vue.createSharedDataIf(() => vue.setSharedData(__sharedData_VFor0, 3, vue.toSharedDataBoolean(_for_item0.value.photos.length > 0)), () => {
            vue.createSharedDataFor(vue.setSharedDataScoped(__sharedData_VFor0, 4, vue.createSharedDataVFor(__sharedDataScope, () => new UniDynamicSharedData(__sharedDataScope, { bundleKey: `${__className$1}SharedData`, sharedDataClassId: 3 }))), () => _for_item0.value.photos, (__sharedData_VFor2, _for_item2, _for_key2) => {
              vue.renderSharedDataEffect(() => vue.setSharedDataAttr(__sharedData_VFor2, 1, vue.toSharedDataString(vue.unref(mediaUrl)(_for_item2.value.thumb))));
              return null;
            }, (__sharedData_VFor2, p, i) => vue.setSharedData(__sharedData_VFor2, 0, vue.toDisplayString(i)), 1);
          });
          vue.createSharedDataIf(() => vue.setSharedData(__sharedData_VFor0, 5, vue.toSharedDataBoolean(_for_item0.value.can_revoke)), () => {
            vue.setSharedDataEvent(__sharedData_VFor0, 6, () => revoke(_for_item0.value.id));
          });
          return null;
        }, (__sharedData_VFor0, ev) => vue.setSharedData(__sharedData_VFor0, 0, vue.toDisplayString(ev.id)));
        vue.createSharedDataIf(() => vue.setSharedData(__sharedData, 1, vue.toSharedDataBoolean(items.value.length == 0 && loaded.value)), () => {
        });
        vue.createSharedDataIf(() => vue.setSharedData(__sharedData, 2, vue.toSharedDataBoolean(loading.value)), () => {
        });
        vue.createSharedDataIf(() => vue.setSharedData(__sharedData, 3, vue.toSharedDataBoolean(!hasMore.value && items.value.length > 0)), () => {
        });
        vue.setSharedDataEvent(__sharedData, 6, loadMore);
        vue.setSharedDataAttr(__sharedData, 7, vue.toSharedDataAttrBoolean(false, true));
        return __sharedData;
      };
    }
  });
  const PagesRecordsRecords = /* @__PURE__ */ _export_sfc(_sfc_main$2, [["styles", [_style_0$2]], ["__scriptLang", "ts"]]);
  const _style_0$1 = {};
  const __className = "GenPagesMeMe";
  const _sfc_main$1 = /* @__PURE__ */ vue.defineVaporSharedDataComponent({
    __dynamicSharedData: true,
    __hash: "d4117dca",
    __className,
    __filename: "pages/me/me.uvue",
    __name: "me",
    setup(__props) {
      const __sharedDataRenderer = vue.useSharedDataRenderer();
      const __sharedData = __sharedDataRenderer == "component" ? vue.withSharedDataComponent(new UniDynamicSharedDataComponent(vue.useSharedDataScope(), vue.useSharedDataComponentOptions({ bundleKey: "GenPagesMeMeSharedData", sharedDataClassId: 0 }))) : vue.withSharedDataPage(new UniDynamicSharedDataPage(vue.useSharedDataPageId(), vue.useSharedDataPageOptions({ bundleKey: "GenPagesMeMeSharedData", sharedDataClassId: 0 })));
      vue.useSharedDataScope(__sharedData);
      const userName = vue.ref("");
      const account = vue.ref("");
      const roleLabel = vue.ref("");
      const department = vue.ref("");
      const initial = vue.ref("");
      const today = vue.ref(0);
      const week = vue.ref(0);
      const total = vue.ref(0);
      const showPassword = vue.ref(false);
      const oldPassword = vue.ref("");
      const newPassword = vue.ref("");
      const confirmPassword = vue.ref("");
      const pwdMsg = vue.ref("");
      const saving = vue.ref(false);
      function applyUser(u) {
        if (u == null) {
          return;
        }
        userName.value = u.name == null ? "" : u.name;
        account.value = u.username == null ? "" : u.username;
        roleLabel.value = u.role_label == null ? "" : u.role_label;
        department.value = u.department == null ? "" : u.department;
        initial.value = userName.value.length > 0 ? userName.value.substring(0, 1) : "?";
      }
      function loadMe() {
        get("/api/v1/auth/me", {}).then((data) => {
          applyUser(data);
          saveUser(data);
        }).catch((err) => {
          if (err.statusCode == 401) {
            uni.redirectTo({ url: "/pages/login/login" });
          }
        });
        get("/api/v1/stats/overview", {}).then((data) => {
          today.value = data.today;
          week.value = data.week;
          total.value = data.total;
        }).catch((err) => {
        });
      }
      function togglePassword() {
        showPassword.value = !showPassword.value;
        pwdMsg.value = "";
      }
      function changePassword() {
        if (saving.value) {
          return;
        }
        if (oldPassword.value.length == 0) {
          pwdMsg.value = "请输入当前密码";
          return;
        }
        if (newPassword.value.length < 8) {
          pwdMsg.value = "新密码至少 8 位";
          return;
        }
        if (newPassword.value != confirmPassword.value) {
          pwdMsg.value = "两次输入的新密码不一致";
          return;
        }
        pwdMsg.value = "";
        saving.value = true;
        post("/api/v1/auth/password", { old_password: oldPassword.value, new_password: newPassword.value }).then((data) => {
          saving.value = false;
          oldPassword.value = "";
          newPassword.value = "";
          confirmPassword.value = "";
          showPassword.value = false;
          uni.showToast({ title: "密码已修改", icon: "success" });
        }).catch((err) => {
          saving.value = false;
          pwdMsg.value = err.message;
        });
      }
      function doLogout() {
        uni.showModal({
          title: "退出登录",
          content: "退出后需要重新输入账号密码，确定退出吗？",
          success: (res) => {
            if (res.confirm) {
              clearToken();
              clearCredential();
              uni.reLaunch({ url: "/pages/login/login" });
            }
          }
        });
      }
      vue.onShow(() => {
        if (getToken().length == 0) {
          uni.redirectTo({ url: "/pages/login/login" });
          return;
        }
        const cached = getUser();
        applyUser(cached);
        loadMe();
      });
      return () => {
        "raw js";
        const _component_input = vue.resolveComponent("input");
        vue.renderSharedDataEffect(() => {
          vue.setSharedData(__sharedData, 13, vue.toDisplayString(initial.value));
          vue.setSharedData(__sharedData, 14, vue.toDisplayString(userName.value));
          vue.setSharedData(__sharedData, 15, vue.toDisplayString(roleLabel.value));
        });
        vue.createSharedDataIf(() => vue.setSharedData(__sharedData, 0, vue.toSharedDataBoolean(department.value.length > 0)), () => {
          vue.renderSharedDataEffect(() => vue.setSharedData(__sharedData, 1, vue.toDisplayString(department.value)));
        });
        vue.setSharedDataEvent(__sharedData, 10, togglePassword);
        vue.renderSharedDataEffect(() => {
          vue.setSharedData(__sharedData, 16, vue.toDisplayString(account.value));
          vue.setSharedData(__sharedData, 17, vue.toDisplayString(today.value));
          vue.setSharedData(__sharedData, 18, vue.toDisplayString(week.value));
          vue.setSharedData(__sharedData, 19, vue.toDisplayString(total.value));
          vue.setSharedData(__sharedData, 20, vue.toDisplayString(showPassword.value ? "收起" : "›"));
        });
        vue.createSharedDataIf(() => vue.setSharedData(__sharedData, 2, vue.toSharedDataBoolean(showPassword.value)), () => {
          const _on_update_value = (_value) => oldPassword.value = _value;
          const n28 = vue.createSharedDataComponentWithFallback(_component_input, "0ef4fa80", {
            class: "pwd-input",
            value: () => oldPassword.value,
            "onUpdate:value": () => _on_update_value,
            password: "",
            placeholder: "当前密码"
          });
          vue.setSharedData(__sharedData, 3, n28?.sharedData ?? null);
          const _on_update_value1 = (_value) => newPassword.value = _value;
          const n29 = vue.createSharedDataComponentWithFallback(_component_input, "0ef4fe0b", {
            class: "pwd-input",
            value: () => newPassword.value,
            "onUpdate:value": () => _on_update_value1,
            password: "",
            placeholder: "新密码（至少 8 位，含字母和数字）"
          });
          vue.setSharedData(__sharedData, 4, n29?.sharedData ?? null);
          const _on_update_value2 = (_value) => confirmPassword.value = _value;
          const n30 = vue.createSharedDataComponentWithFallback(_component_input, "0ef501e3", {
            class: "pwd-input",
            value: () => confirmPassword.value,
            "onUpdate:value": () => _on_update_value2,
            password: "",
            placeholder: "确认新密码"
          });
          vue.setSharedData(__sharedData, 5, n30?.sharedData ?? null);
          vue.createSharedDataIf(() => vue.setSharedData(__sharedData, 6, vue.toSharedDataBoolean(pwdMsg.value.length > 0)), () => {
            vue.renderSharedDataEffect(() => vue.setSharedData(__sharedData, 7, vue.toDisplayString(pwdMsg.value)));
          });
          vue.setSharedDataEvent(__sharedData, 8, changePassword);
          vue.renderSharedDataEffect(() => vue.setSharedData(__sharedData, 9, vue.toDisplayString(saving.value ? "保存中…" : "保存")));
        });
        vue.setSharedDataEvent(__sharedData, 11, doLogout);
        vue.setSharedDataAttr(__sharedData, 12, vue.toSharedDataAttrBoolean(false, true));
        return __sharedData;
      };
    }
  });
  const PagesMeMe = /* @__PURE__ */ _export_sfc(_sfc_main$1, [["styles", [_style_0$1]], ["__scriptLang", "ts"]]);
  __definePage("pages/login/login", PagesLoginLogin);
  __definePage("pages/evaluate/evaluate", PagesEvaluateEvaluate);
  __definePage("pages/records/records", PagesRecordsRecords);
  __definePage("pages/me/me", PagesMeMe);
  const ON_SHOW = "onShow";
  const ON_HIDE = "onHide";
  const ON_LAUNCH = "onLaunch";
  const ON_UNLOAD = "onUnload";
  function isUniApp(target) {
    const proxy = target === null || target === void 0 ? void 0 : target.proxy;
    const ctx = target === null || target === void 0 ? void 0 : target.ctx;
    const type = target === null || target === void 0 ? void 0 : target.type;
    return (proxy === null || proxy === void 0 ? void 0 : proxy.$mpType) === "app" || (ctx === null || ctx === void 0 ? void 0 : ctx.$mpType) === "app" || (type === null || type === void 0 ? void 0 : type.mpType) === "app";
  }
  function getAppVm() {
    const app = getApp({ allowDefault: true });
    return app === null || app === void 0 ? void 0 : app.$vm;
  }
  function removeAppHook(vm, name, hook, originalHook, target) {
    const hooks = vm.$[name];
    if (!Array.isArray(hooks)) {
      return;
    }
    for (let i = hooks.length - 1; i >= 0; i--) {
      const appHook = hooks[i];
      if (appHook === hook || originalHook && appHook.__uni_app_hook === originalHook && appHook.__uni_app_target === target) {
        hooks.splice(i, 1);
      }
    }
  }
  function isTargetInvalid(target) {
    var _a;
    return (target === null || target === void 0 ? void 0 : target.isUnmounted) || (target === null || target === void 0 ? void 0 : target.__isUnload) || ((_a = target === null || target === void 0 ? void 0 : target.root) === null || _a === void 0 ? void 0 : _a.__isUnload);
  }
  function queueRemoveAppHook(removeHook) {
    Promise.resolve().then(removeHook);
  }
  function injectAppHook(lifecycle, hook, target) {
    const isAppInstance = isUniApp(target);
    const appVm = getAppVm();
    const appInstance = isAppInstance ? target : appVm === null || appVm === void 0 ? void 0 : appVm.$;
    if (appInstance) {
      if (isAppInstance) {
        vue.injectHook(lifecycle, hook, appInstance);
        return;
      }
      let isRemoved = false;
      let wrappedHook;
      const removeHook = () => {
        if (isRemoved || !wrappedHook) {
          return;
        }
        isRemoved = true;
        const appVm2 = getAppVm();
        appVm2 && removeAppHook(appVm2, lifecycle, wrappedHook, hook, target);
      };
      const appHook = (...args) => {
        if (isRemoved || isTargetInvalid(target)) {
          queueRemoveAppHook(removeHook);
          return;
        }
        return hook(...args);
      };
      wrappedHook = vue.injectHook(lifecycle, appHook, appInstance);
      if (wrappedHook) {
        wrappedHook.__uni_app_hook = hook;
        wrappedHook.__uni_app_target = target;
        if (isTargetInvalid(target)) {
          removeHook();
        }
      }
      if (target && wrappedHook) {
        vue.onBeforeUnmount(() => removeHook(), target);
        vue.injectHook(ON_UNLOAD, () => removeHook(), target);
      }
    }
  }
  const createLifeCycleHook = (lifecycle, flag = 0) => (hook, target = vue.getCurrentInstance()) => {
    if (vue.isInSSRComponentSetup)
      return;
    if (flag === 1) {
      injectAppHook(lifecycle, hook, target);
      return;
    }
    vue.injectHook(lifecycle, hook, target);
  };
  const onShow = /* @__PURE__ */ createLifeCycleHook(
    ON_SHOW,
    2
    /* HookFlags.PAGE */
  );
  const onHide = /* @__PURE__ */ createLifeCycleHook(
    ON_HIDE,
    2
    /* HookFlags.PAGE */
  );
  const onLaunch = /* @__PURE__ */ createLifeCycleHook(
    ON_LAUNCH,
    1
    /* HookFlags.APP */
  );
  const _style_0 = {};
  const _sfc_main = /* @__PURE__ */ vue.defineVaporSharedDataComponent({
    __name: "App",
    setup(__props) {
      onLaunch(() => {
        uni.__f__("log", "at App.uvue:5", "App Launch");
      });
      onShow(() => {
        uni.__f__("log", "at App.uvue:9", "App Show");
      });
      onHide(() => {
        uni.__f__("log", "at App.uvue:13", "App Hide");
      });
    }
  });
  const App = /* @__PURE__ */ _export_sfc(_sfc_main, [["styles", [_style_0]], ["__scriptLang", "ts"]]);
  const __global__ = typeof globalThis === "undefined" ? Function("return this")() : globalThis;
  __global__.__uniX = true;
  uni.report = function() {
  };
  function createApp() {
    const app = vue.createSSRApp(App);
    return {
      app
    };
  }
  createApp().app.mount("#app");
})(Vue);
//# sourceMappingURL=file:///E:/PycharmProjects/comprehensive_quality/mobile/unpackage/cache/vapor/.app-android/sourcemap/app-service.js.map
