/* @odoo-module */
import core from 'web.core';
import SystrayMenu from 'web.SystrayMenu';
import Widget from 'web.Widget';
import rpc from 'web.rpc';

const SystrayWidget = Widget.extend({
  template: 'IconSystrayDropdown',
  events: {
    'click .o-dropdown': '_onClickDropdown',
    'click .o_worksheet': '_onChannelClick',
    'click .o_ws_task': '_onClickTask',
    'mouseup .task-item': '_onMouseUpTask', // Bind the mouseup event
    'mouseup .projects': '_onMouseUpproject', // Bind the mouseup event
    'click .o_sub_task': '_onClickSubTask',
  },

  init: function (parent, options) {
    this._super(parent, options);
    this.projectsData = [];
    this.tasksByUser = [];
    this.subTasksData = [];
    this.loadProjectsData();
    this.loadUserTasks();
    this.loadSubTasks();

  },
    _onMouseUpTask:function(ev){
   this.$('#systray_notif').hide();
  },
    _onMouseUpproject:function(ev){
   this.$('#systray_notif').hide();
  },

  _onClickDropdown: function (ev) {
    const dropBox = this.$('#systray_notif');
    dropBox.toggle();
    $('.o_ws_task').removeClass('active');
    $('.o_sub_task').removeClass('active');
    $('.o_worksheet').addClass('active');
    this.loadProjectsData();
    this.updateContent();
    this.setupDocumentClickListener(dropBox);
  },
    updateContent: function () {

    $('.systray_notification').html(core.qweb.render("ProjectDetails", { projectstData: this.projectstData }));
  },


    _onChannelClick: function (ev) {
    ev.stopPropagation();
    this.loadProjectsData();
    const channelName = $(ev.currentTarget).text().trim();
    $('.o_ws_task').removeClass('active');
    $('.o_worksheet').addClass('active');
    $('.o_sub_task').removeClass('active');
    this.updateContentWithExistingData();
  },

  _onClickTask: function (ev) {
    ev.stopPropagation();
    this.loadUserTasks();
    $('.o_worksheet').removeClass('active');
    $('.o_ws_task').addClass('active');
    $('.o_sub_task').removeClass('active');
    this.updateContentWithDoneTasks();
  },

  _onClickSubTask: function (ev) {
    ev.stopPropagation();
    this.loadSubTasks();
    $('.o_worksheet').removeClass('active');
    $('.o_ws_task').removeClass('active');
    $('.o_sub_task').addClass('active');
    this.updateContentWithSubTasks();
  },


  loadUserTasks: function () {
    const self = this;
    return rpc.query({
      model: 'task.monitor',
      method: 'load_project_tasks',
    }).then(function (result) {
      self.tasksByUser = result;
      self.updateContentWithDoneTasks();
      self.updateNotificationBadgeTask(result.count);
      // Bind click events for task items
      $('.task-item').on('click', function() {
        const taskId = $(this).data('task-id');
        self.redirecttask(taskId);
      });
    });
  },


  updateNotificationBadgeTask: function (count) {
    $('#notification_badge_Task').text(count);
    },

  updateContentWithDoneTasks: function () {
    const doneTasksHTML = core.qweb.render("TasksDetails", { tasksByUser: this.tasksByUser });
    $('.systray_notification').html(doneTasksHTML);
  },
  redirecttask: function (taskId) {
     this.$('#systray_notif').hide();
    const taskaction = {
        type: 'ir.actions.act_window',
        res_model: 'project.task',
        name: 'Task',
        view_mode: 'form',
        res_id: taskId, // Directly specify the record ID
        views: [[false, 'form']], // Specify that you want to use the form view
        target: 'current',
    };
    this.do_action(taskaction);

},


  loadProjectsData: function () {
    const self = this;
    rpc.query({
      model: 'task.monitor',
      method: 'load_project',
    }).then(function (data) {
      self.projectstData = data;
      self.updateContentWithExistingData();
      self.updateNotificationBadgeProject(data.count);
      // Bind click events for project items
      $('.projects').on('click', function() {
        const projectId = $(this).data('project-id');
        self.redirectToproject(projectId);

      });
    });
  },
    updateContentWithExistingData: function () {
    $('.systray_notification').html(core.qweb.render("ProjectDetails", { projectstData: this.projectstData }));
  },
  updateNotificationBadgeProject: function (count) {
    $('#notification_badge_project').text(count);
    },

    redirectToproject: function (projectId) {
    const self = this;
    self._rpc({
        model: 'project.project',
        method: 'action_open_task',
        args: [projectId],
        context: {
            'force_set_is_new': true
        }
    });
        const action = {
        type: 'ir.actions.act_window',
        res_model: 'project.project',
        name: 'Project',
        view_mode: 'form',
        res_id: projectId, // Directly specify the record ID
        views: [[false, 'form']], // Specify that you want to use the form view
        target: 'current',
    };

    this.do_action(action);
},
    /////////////////////////////////////////////////////////////

//  redirectToproject: function (projectId) {
//
//    const action = {
//        type: 'ir.actions.act_window',
//        res_model: 'project.project',
//        name: 'Project',
//        view_mode: 'form',
//        res_id: projectId, // Directly specify the record ID
//        views: [[false, 'form']], // Specify that you want to use the form view
//        target: 'current',
//    };
//
//    this.do_action(action);
//},
updateNotificationBadge: function (count) {
    $('#notification_badge').text(count);
    },

loadSubTasks: function () {
    const self = this;
    return rpc.query({
        model: 'task.monitor',
        method: 'load_sub_tasks',
    }).then(function (result) {
        self.subTasksData = result;
        self.updateContentWithSubTasks();
        self.updateNotificationBadge(result.count);
        $('.sub-task').on('click', function() {
            const taskId = $(this).data('sub_id');
            self.redirectsubtasktask(taskId);
        });
    });
},

updateNotificationBadge: function (count) {
    $('#notification_badge').text(count);
    },

redirectsubtasktask: function (taskId) {
    const self = this;
    self._rpc({
        model: 'project.task',
        method: 'action_open_task',
        args: [taskId],
        context: {
            'force_set_is_new': true
        }
    });
    const action = {
        type: 'ir.actions.act_window',
        res_model: 'project.task',
        name: 'Project',
        view_mode: 'form',
        res_id: taskId, // Directly specify the record ID
        views: [[false, 'form']], // Specify that you want to use the form view
        target: 'current',
        context: {
            'force_set_is_new': true
        },
    };
    this.$('#systray_notif').hide();
    this.do_action(action);


//      const action = {
//        type: 'ir.actions.act_window',
//        res_model: 'project.task',
//        name: 'Project',
//        view_mode: 'form',
//        res_id: taskId, // Directly specify the record ID
//        views: [[false, 'form']], // Specify that you want to use the form view
//        target: 'current',
//        context: {
//            'force_set_is_new': true
//        },
//    };
//    this.$('#systray_notif').hide();
//    this.do_action(action);

},




//redirectsubtasktask: function (taskId) {
//    const action = {
//        type: 'ir.actions.act_window',
//        res_model: 'project.task',
//        name: 'Project',
//        view_mode: 'form',
//        res_id: taskId, // Directly specify the record ID
//        views: [[false, 'form']], // Specify that you want to use the form view
//        target: 'current',
//        context: {
//            'force_set_is_new': true
//        },
//    };
//    this.$('#systray_notif').hide();
//    this.do_action(action);
//},

  updateContentWithSubTasks: function () {
    const subTasksHTML = core.qweb.render("SystraySubTasks", { subTasksData: this.subTasksData });
    $('.systray_notification').html(subTasksHTML);
  },

  checkForPlayButtonAndChangeHeaderColor: function () {
    $('.systray_notification .user-divider').each(function () {
      var hasPlay = $(this).find('.fa-play').length > 0;
      if (hasPlay) {
        $(this).find('.worksheet-table th').css('background-color', '#D3D3D3');
      } else {
        $(this).find('.worksheet-table th').css('background-color', '#714B67');
        $(this).find('.worksheet-table th').css('color', 'white');
      }
    });
  },

    setupDocumentClickListener: function (dropBox) {
    const self = this;
    const documentClickHandler = function (e) {
      if (!$(e.target).closest('.o-dropdown').length && !$(e.target).closest('.systray_notification').length) {
        dropBox.hide();
        $(document).off('click', documentClickHandler);
      }
    };
    $(document).on('click', documentClickHandler);
  },

});

SystrayMenu.Items.push(SystrayWidget);
export default SystrayWidget;
