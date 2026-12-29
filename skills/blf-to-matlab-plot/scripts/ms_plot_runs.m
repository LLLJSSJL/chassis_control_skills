function ms_plot_runs(data, traceLabels, unit, outputBase, window, mode)
% Use ms_run_cases results or a table with Case, Signal, Time_s, Value.
% traceLabels maps the displayed curves in first occurrence order. mode = 'stairs' or 'line'.
if nargin < 5, window = []; end
if nargin < 6, mode = 'stairs'; end
assert(ischar(outputBase) || (isstring(outputBase) && isscalar(outputBase)), ...
    'MS:OutputBase','Supply one output file stem.');
outputBase = char(outputBase);
mode = validatestring(mode,{'stairs','line'});
keys = table(string(data.Case),string(data.Signal), ...
    'VariableNames',{'Case','Signal'});
curves = unique(keys,'rows','stable');
traceLabels = string(traceLabels);
assert(height(curves)>0 && numel(traceLabels)==height(curves),'MS:PlotLabels','Supply one label per trace.');
assert(all(isfinite(data.Time_s)) && all(isfinite(data.Value)),'MS:PlotData','Nonfinite plot values.');
assert(~isfile([outputBase '.png']) && ~isfile([outputBase '.pdf']) && ~isfile([outputBase '.fig']), ...
    'MS:PlotOutputs','Use a fresh figure name.');
f = figure('Visible','off','Color','w','Units','pixels','Position',[100 100 1200 650]);
closeFigure = onCleanup(@()close(f));
ax = axes('Parent',f);
hold(ax,'on'); box(ax,'on'); grid(ax,'on');
font = listfonts;
if any(strcmpi(font,'Microsoft YaHei')), ax.FontName = 'Microsoft YaHei'; end
ax.FontSize = 12;
colors = lines(height(curves));
for k = 1:height(curves)
    mask = keys.Case==curves.Case(k) & keys.Signal==curves.Signal(k);
    t = data.Time_s(mask);
    y = data.Value(mask);
    assert(all(diff(t)>=0),'MS:PlotTime','Trace time must increase.');
    args = {'LineWidth',1.5,'Color',colors(k,:),'DisplayName',char(traceLabels(k))};
    if strcmp(mode,'stairs')
        stairs(ax,t,y,args{:});
    else
        plot(ax,t,y,args{:});
    end
end
xlabel(ax,'Time (s)');
ylabel(ax,char(unit),'Interpreter','none');
legend(ax,'show','Interpreter','none','Location','best');
if ~isempty(window), xlim(ax,window); end
drawnow;
exportgraphics(ax,[outputBase '.png'],'Resolution',300);
exportgraphics(ax,[outputBase '.pdf'],'ContentType','vector');
savefig(f,[outputBase '.fig']);
end
